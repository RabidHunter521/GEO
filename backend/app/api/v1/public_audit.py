"""The free AI visibility check on seenby.my (public, no credential).

POST starts a check and returns its id; GET polls it. Both are hidden (404)
unless FREE_AUDIT_ENABLED is on. Money is bounded in free_audit_service by
database-backed daily caps; the per-IP rate limits here are a first layer and
fail open if Redis is down.
"""
import uuid

import structlog
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.rate_limit import rate_limit
from app.schemas.free_audit import FreeAuditPublic, FreeAuditRequest, FreeAuditStarted
from app.models.free_audit import FreeAudit
from app.services import free_audit_service as service

logger = structlog.get_logger()

# SECURITY: OWASP ID: LLM10 (Endpoint Hardening) | Level: Moderate |
# Pattern: token_budget_limiter (per-IP request limit, first layer only) |
# Applied by: llm-secure-patterns v1.0.0 / LLM Endpoint Hardening | 2026-12-16
# Per-IP, not per-user: the page has no accounts. It fails open, which is why
# the hard caps live in the database (free_audit_service).
_start_limit = rate_limit("free_audit_start", max_requests=3, window_seconds=3600)
_poll_limit = rate_limit("free_audit_poll", max_requests=60, window_seconds=60)

router = APIRouter(prefix="/public/audit", tags=["public-audit"])

_BUSY = "The free check is busy right now. Book a call and we'll run it for you."


def _require_enabled() -> None:
    if not settings.FREE_AUDIT_ENABLED:
        raise HTTPException(status_code=404, detail="Not found")


def _enqueue(audit_id: uuid.UUID) -> None:
    # Imported here so the API process does not load Celery at import time.
    from workers.tasks.free_audit_tasks import run_free_audit

    run_free_audit.delay(str(audit_id))


@router.post(
    "",
    response_model=FreeAuditStarted,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(_require_enabled), Depends(_start_limit)],
)
def start_free_audit(body: FreeAuditRequest, response: Response, db: Session = Depends(get_db)):
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    if body.company_fax:
        # A bot filled the hidden field. Answer like a success so it learns
        # nothing; the id points at no row and polls 404.
        return FreeAuditStarted(id=uuid.uuid4(), status="pending")
    try:
        audit, created = service.request_audit(
            db,
            domain=body.website,
            business_name=body.business_name,
            industry=body.industry,
            location=body.location,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except service.FreeAuditUnavailable as exc:
        logger.info("free_audit_refused", reason=exc.reason)
        raise HTTPException(status_code=503, detail=_BUSY)

    if created:
        try:
            _enqueue(audit.id)
        except Exception as exc:
            logger.error("free_audit_enqueue_failed", audit_id=str(audit.id), error=str(exc))
            service.mark_failed(db, audit, "Could not queue the check")
            raise HTTPException(status_code=503, detail=_BUSY)
    return FreeAuditStarted(id=audit.id, status=audit.status)


@router.get(
    "/{audit_id}",
    response_model=FreeAuditPublic,
    dependencies=[Depends(_require_enabled), Depends(_poll_limit)],
)
def get_free_audit(audit_id: uuid.UUID, response: Response, db: Session = Depends(get_db)):
    response.headers["X-Robots-Tag"] = "noindex, nofollow"
    audit = db.get(FreeAudit, audit_id)
    if audit is None:
        raise HTTPException(status_code=404, detail="Not found")
    return FreeAuditPublic.from_model(audit, service.teaser_score(audit))
