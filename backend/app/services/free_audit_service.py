"""The free AI visibility check behind seenby.my's lead-magnet page.

A visitor types their business name, website, what they do and where. We ask
AI a few fixed buyer questions ("Best {industry} in {location}") and report
how many named them — Seen by AI / Not seen by AI — then offer a call.

This is the only path where someone with no account can make SeenBy spend
money, so the controls matter more than the feature:

* Off by default (settings.FREE_AUDIT_ENABLED).
* Fixed question templates; visitor text only fills slots and is limited to a
  short, plain character set.
* Hard daily caps read from the database, not Redis: checks started per UTC
  day, free-check spend per UTC day, and the global daily budget. The per-IP
  rate limit on the route is a first layer only, because it fails open.
* The spend cap is checked again before every provider call, so a burst that
  slipped past the start-time check cannot run far past it.
* A repeat check for the same business returns the earlier result.
* Nothing the AI said is kept or returned — only a yes/no per question.
"""

from __future__ import annotations

import re
import uuid
from collections.abc import Callable
from datetime import datetime, timedelta
from decimal import Decimal

import structlog
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants import (
    FREE_AUDIT_COUNTRY,
    FREE_AUDIT_PLATFORMS,
    FREE_AUDIT_QUESTION_TEMPLATES,
    FREE_AUDIT_REUSE_DAYS,
    FREE_AUDIT_SERVICE,
    FREE_AUDIT_STATUS_COMPLETED,
    FREE_AUDIT_STATUS_FAILED,
    FREE_AUDIT_STATUS_PENDING,
    FREE_AUDIT_STATUS_RUNNING,
)
from app.core.time import utcnow
from app.models.free_audit import FreeAudit
from app.services import budget_service
from app.services.brand_detection import detect_brand_in_answer
from app.services.cost_tracker import record_llm_usage
from app.services.platform_clients import get_platform_client
from app.services.provenance_service import normalize_domain

logger = structlog.get_logger()

# Letters (any script), digits, spaces and a little punctuation. Enough for
# "Klinik Pergigian Dr. Tan & Co (Bangsar)"; not enough to smuggle a prompt.
_TEXT_RE = re.compile(r"^[\w\s&'.,()/-]+$", re.UNICODE)
_LIMITS = {"business_name": (2, 80), "industry": (2, 60), "location": (2, 60)}

ClientFactory = Callable[[str, str | None], object]


class FreeAuditUnavailable(Exception):
    """The check cannot start now. `reason` is for logs, never the visitor:
    disabled, daily_limit, free_budget or global_budget."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def clean_text(field: str, value: str) -> str:
    """Collapse whitespace and enforce the length and character rules."""
    text = " ".join((value or "").split())
    low, high = _LIMITS[field]
    if not low <= len(text) <= high:
        raise ValueError(f"{field} must be {low}-{high} characters")
    if not _TEXT_RE.match(text):
        raise ValueError(f"{field} has characters we can't use")
    return text


def clean_domain(value: str) -> str:
    domain = normalize_domain((value or "").strip())
    if not domain or len(domain) > 253:
        raise ValueError("Enter a website like yourbusiness.com.my")
    return domain


def questions_for(industry: str, location: str) -> list[str]:
    return [t.format(industry=industry, location=location) for t in FREE_AUDIT_QUESTION_TEMPLATES]


def _day_start(now: datetime) -> datetime:
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


def _free_spend_today(db: Session) -> Decimal:
    return budget_service.service_spend_today(FREE_AUDIT_SERVICE, db)


def _spend_block(db: Session) -> str | None:
    """Why spending must stop now, or None. Checked at start and per call."""
    # SECURITY: OWASP ID: LLM10 (Endpoint Hardening) | Level: Moderate |
    # Pattern: token_budget_limiter (spend circuit breaker, DB-backed) |
    # Applied by: llm-secure-patterns v1.0.0 / LLM Endpoint Hardening | 2026-12-16
    free_cap = settings.FREE_AUDIT_DAILY_USD
    if free_cap <= 0 or _free_spend_today(db) >= Decimal(str(free_cap)):
        return "free_budget"
    global_cap = settings.BUDGET_GLOBAL_DAILY_USD
    if global_cap > 0 and budget_service.global_spend_today(db) >= Decimal(str(global_cap)):
        return "global_budget"
    return None


def _recent_match(
    db: Session, domain: str, industry: str, location: str, now: datetime
) -> FreeAudit | None:
    since = now - timedelta(days=FREE_AUDIT_REUSE_DAYS)
    return (
        db.query(FreeAudit)
        .filter(
            FreeAudit.domain == domain,
            func.lower(FreeAudit.industry) == industry.lower(),
            func.lower(FreeAudit.location) == location.lower(),
            FreeAudit.status != FREE_AUDIT_STATUS_FAILED,
            FreeAudit.created_at >= since,
        )
        .order_by(FreeAudit.created_at.desc())
        .first()
    )


def request_audit(
    db: Session,
    *,
    domain: str,
    business_name: str,
    industry: str,
    location: str,
    now: datetime | None = None,
) -> tuple[FreeAudit, bool]:
    """Start a check, or hand back a recent one for the same business.

    Returns (audit, created). Raises ValueError for bad input and
    FreeAuditUnavailable when the check is off or a daily cap is reached.
    """
    now = now or utcnow()
    if not settings.FREE_AUDIT_ENABLED:
        raise FreeAuditUnavailable("disabled")

    domain = clean_domain(domain)
    business_name = clean_text("business_name", business_name)
    industry = clean_text("industry", industry)
    location = clean_text("location", location)

    existing = _recent_match(db, domain, industry, location, now)
    if existing is not None:
        return existing, False

    # SECURITY: OWASP ID: LLM10 (Endpoint Hardening) | Level: Moderate |
    # Pattern: token_budget_limiter (daily request cap, DB-backed) |
    # Applied by: llm-secure-patterns v1.0.0 / LLM Endpoint Hardening | 2026-12-16
    # Count-then-insert is not atomic, so concurrent starts can overshoot the
    # count by the number in flight; the per-call spend check in run_audit is
    # what bounds money.
    started_today = (
        db.query(func.count(FreeAudit.id)).filter(FreeAudit.created_at >= _day_start(now)).scalar()
        or 0
    )
    if started_today >= settings.FREE_AUDIT_DAILY_LIMIT:
        raise FreeAuditUnavailable("daily_limit")
    blocked = _spend_block(db)
    if blocked:
        raise FreeAuditUnavailable(blocked)

    audit = FreeAudit(
        domain=domain,
        business_name=business_name,
        industry=industry,
        location=location,
        status=FREE_AUDIT_STATUS_PENDING,
        created_at=now,
    )
    db.add(audit)
    db.commit()
    db.refresh(audit)
    logger.info("free_audit_requested", audit_id=str(audit.id), domain=domain)
    return audit, True


def mark_failed(db: Session, audit: FreeAudit, error: str) -> None:
    audit.status = FREE_AUDIT_STATUS_FAILED
    audit.error = error[:255]
    audit.completed_at = utcnow()
    db.commit()


def run_audit(
    audit_id: uuid.UUID,
    db: Session,
    client_factory: ClientFactory = get_platform_client,
) -> FreeAudit | None:
    """Ask each platform each question and record Seen by AI / Not seen by AI."""
    audit = db.get(FreeAudit, audit_id)
    if audit is None or audit.status != FREE_AUDIT_STATUS_PENDING:
        return audit
    audit.status = FREE_AUDIT_STATUS_RUNNING
    db.commit()

    # The website itself counts as the brand too: an answer that links or
    # names yourbusiness.com.my is seeing the business.
    aliases = [audit.domain]
    results: list[dict] = []
    for platform in FREE_AUDIT_PLATFORMS:
        try:
            client = client_factory(platform, FREE_AUDIT_COUNTRY)
        except Exception as exc:
            logger.warning("free_audit_platform_unavailable", platform=platform, error=str(exc))
            continue
        for question in questions_for(audit.industry, audit.location):
            blocked = _spend_block(db)
            if blocked:
                logger.warning("free_audit_stopped_by_cap", audit_id=str(audit.id), reason=blocked)
                break
            try:
                answer = client.query(question)
            except Exception as exc:
                logger.warning(
                    "free_audit_query_failed", audit_id=str(audit.id), platform=platform, error=str(exc)
                )
                results.append({"platform": platform, "question": question, "seen": None})
                continue
            record_llm_usage(
                service=FREE_AUDIT_SERVICE,
                model=answer.model,
                input_tokens=answer.input_tokens,
                output_tokens=answer.output_tokens,
                search_count=answer.search_requests,
                client_id=None,
                db=db,
            )
            # Commit per call so the next call's spend check sees this one.
            db.commit()
            seen = detect_brand_in_answer(answer.text, audit.business_name, aliases)
            results.append({"platform": platform, "question": question, "seen": bool(seen)})

    answered = [r for r in results if r["seen"] is not None]
    audit.results = results
    if not answered:
        mark_failed(db, audit, "No AI answers could be fetched")
        return audit
    audit.question_count = len(answered)
    audit.seen_count = sum(1 for r in answered if r["seen"])
    audit.status = FREE_AUDIT_STATUS_COMPLETED
    audit.completed_at = utcnow()
    db.commit()
    logger.info(
        "free_audit_completed",
        audit_id=str(audit.id),
        seen=audit.seen_count,
        asked=audit.question_count,
    )
    return audit


def teaser_score(audit: FreeAudit) -> int | None:
    if not audit.question_count:
        return None
    return round(100 * (audit.seen_count or 0) / audit.question_count)
