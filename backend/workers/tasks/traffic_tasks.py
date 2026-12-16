# backend/workers/tasks/traffic_tasks.py
import structlog

from workers.celery_app import celery_app
from app.core.database import SessionLocal

logger = structlog.get_logger()


@celery_app.task(name="workers.tasks.traffic_tasks.sync_all_ga4_traffic")
def sync_all_ga4_traffic() -> dict:
    """Daily beat entrypoint for the GA4 AI-referral sync. Thin: which
    clients and how failures are handled live in ga4_traffic_service."""
    from app.services.ga4_traffic_service import sync_all_clients_traffic

    logger.info("sync_all_ga4_traffic_started")
    db = SessionLocal()
    try:
        return sync_all_clients_traffic(db).as_dict()
    finally:
        db.close()
