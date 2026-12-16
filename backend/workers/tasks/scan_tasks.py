# backend/workers/tasks/scan_tasks.py
import uuid
import structlog
from workers.celery_app import celery_app
from app.core.database import SessionLocal
from app.services.scan_service import run_scan

logger = structlog.get_logger()


@celery_app.task(name="workers.tasks.scan_tasks.execute_scan", bind=True)
def execute_scan(self, scan_id: str) -> dict:
    logger.info("execute_scan_task_started", scan_id=scan_id)
    db = SessionLocal()
    try:
        run_scan(uuid.UUID(scan_id), db)
        return {"status": "completed", "scan_id": scan_id}
    finally:
        db.close()


@celery_app.task(name="workers.tasks.scan_tasks.run_scheduled_scans")
def run_scheduled_scans() -> dict:
    """Daily beat entrypoint for scheduled scans (CLAUDE.md §5). Thin: who is
    due lives in scheduled_scan_service; each client gets its own staggered
    start_scheduled_scan."""
    from app.services.scheduled_scan_service import plan_scheduled_run

    logger.info("run_scheduled_scans_started")
    db = SessionLocal()
    try:
        plan = plan_scheduled_run(
            db,
            lambda client_id, countdown: start_scheduled_scan.apply_async(
                args=[client_id], countdown=countdown
            ),
        )
        result = {
            "queued": len(plan.queued),
            "deferred": len(plan.deferred),
            "failed_to_queue": len(plan.failed_to_queue),
        }
        logger.info("run_scheduled_scans_finished", **result)
        return result
    finally:
        db.close()


@celery_app.task(name="workers.tasks.scan_tasks.start_scheduled_scan")
def start_scheduled_scan(client_id: str) -> dict:
    """One client's scheduled scan. Re-checks the guardrails at start time,
    then runs the exact same run_scan a manual trigger runs."""
    from app.services.scheduled_scan_service import begin_scheduled_scan

    logger.info("start_scheduled_scan_task_started", client_id=client_id)
    db = SessionLocal()
    try:
        scan_id = begin_scheduled_scan(uuid.UUID(client_id), db)
        if scan_id is None:
            return {"status": "skipped", "client_id": client_id}
        run_scan(scan_id, db)
        return {"status": "completed", "scan_id": str(scan_id)}
    finally:
        db.close()
