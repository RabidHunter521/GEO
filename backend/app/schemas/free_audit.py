"""Contracts for the public free AI visibility check.

Served with no credential, so the response carries only what the visitor's
own page needs: a status, the questions asked and a Seen by AI yes/no for
each. No AI answer text, no internal error detail.
"""
import uuid
from datetime import timedelta
from typing import Literal

from pydantic import BaseModel, Field

from app.core.constants import (
    FREE_AUDIT_STATUS_FAILED,
    FREE_AUDIT_STATUS_PENDING,
    FREE_AUDIT_STATUS_RUNNING,
)
from app.core.time import utcnow
from app.models.free_audit import FreeAudit

# A check still pending or running after this long had its worker die; tell
# the visitor it failed rather than leave their page spinning.
STALE_AFTER = timedelta(minutes=10)

FreeAuditStatus = Literal["pending", "running", "completed", "failed"]


class FreeAuditRequest(BaseModel):
    # SECURITY: OWASP ID: LLM01/LLM10 (Endpoint Hardening) | Level: Moderate |
    # Pattern: token_budget_limiter (input size cap before any model call) |
    # Applied by: llm-secure-patterns v1.0.0 / LLM Endpoint Hardening | 2026-12-16
    # Field caps here; the character rules are applied in free_audit_service.
    website: str = Field(min_length=3, max_length=253)
    business_name: str = Field(min_length=2, max_length=80)
    industry: str = Field(min_length=2, max_length=60)
    location: str = Field(min_length=2, max_length=60)
    # Honeypot: hidden on the page, so a person leaves it empty.
    company_fax: str = Field(default="", max_length=200)


class FreeAuditStarted(BaseModel):
    id: uuid.UUID
    status: FreeAuditStatus


class FreeAuditQuestion(BaseModel):
    platform: str
    question: str
    seen: bool | None


class FreeAuditPublic(BaseModel):
    id: uuid.UUID
    status: FreeAuditStatus
    business_name: str
    questions: list[FreeAuditQuestion] = []
    seen_count: int | None = None
    question_count: int | None = None
    score: int | None = None

    @classmethod
    def from_model(cls, audit: FreeAudit, score: int | None) -> "FreeAuditPublic":
        status = audit.status
        if (
            status in (FREE_AUDIT_STATUS_PENDING, FREE_AUDIT_STATUS_RUNNING)
            and audit.created_at < utcnow() - STALE_AFTER
        ):
            status = FREE_AUDIT_STATUS_FAILED
        return cls(
            id=audit.id,
            status=status,
            business_name=audit.business_name,
            questions=[FreeAuditQuestion(**r) for r in (audit.results or [])],
            seen_count=audit.seen_count,
            question_count=audit.question_count,
            score=score,
        )


