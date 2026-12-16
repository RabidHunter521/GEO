# backend/workers/tasks/free_audit_tasks.py
import uuid

import structlog

from app.core.database import SessionLocal
from app.services.free_audit_service import run_audit
from workers.celery_app import celery_app

logger = structlog.get_logger()


@celery_app.task(name="workers.tasks.free_audit_tasks.run_free_audit")
def run_free_audit(audit_id: str) -> dict:
    """Run one public free AI visibility check (a few grounded AI questions)."""
    db = SessionLocal()
    try:
        audit = run_audit(uuid.UUID(audit_id), db)
        return {"audit_id": audit_id, "status": audit.status if audit else "missing"}
    except Exception:
        logger.exception("free_audit_task_failed", audit_id=audit_id)
        raise
    finally:
        db.close()
