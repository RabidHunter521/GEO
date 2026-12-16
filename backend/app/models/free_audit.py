import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.constants import FREE_AUDIT_STATUS_PENDING
from app.core.time import utcnow
from app.models.base import Base


class FreeAudit(Base):
    """One free AI visibility check run from the public website.

    Not tied to a client: a visitor is not a client until they book a call.
    Deliberately thin — what the visitor typed, the per-question Seen by AI /
    Not seen by AI outcome and a status. No IP address, no email and no AI
    answer text is stored; the answers stay with the provider.

    Lifecycle: pending (row written, task queued) -> running -> completed or
    failed. See free_audit_service.
    """

    __tablename__ = "free_audits"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    domain: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    business_name: Mapped[str] = mapped_column(String(80), nullable=False)
    industry: Mapped[str] = mapped_column(String(60), nullable=False)
    location: Mapped[str] = mapped_column(String(60), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default=FREE_AUDIT_STATUS_PENDING)
    # [{"platform": "gemini", "question": "...", "seen": true | false | null}]
    # seen is null when that question could not be asked (provider error).
    results: Mapped[list | None] = mapped_column(JSON, nullable=True)
    seen_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    question_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow, index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
