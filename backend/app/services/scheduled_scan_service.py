"""Scheduled scans (CLAUDE.md §5, allowed since 2026-10-02).

Two thin Celery tasks drive this (workers/tasks/scan_tasks.py):

1. run_scheduled_scans (daily beat) calls plan_scheduled_run, which picks the
   due clients and queues one start_scheduled_scan per client, spaced
   AUTO_SCAN_STAGGER_SECONDS apart. No Scan row exists yet at this point, so
   a queued start can never be mistaken for a stuck scan by the stale reaper.
2. start_scheduled_scan (when its countdown ends) calls begin_scheduled_scan,
   which re-checks every guardrail against the database as it is THEN, and
   only then creates the pending Scan row. The task runs it through
   scan_service.run_scan, the same function a manual trigger's execute_scan
   uses. There is no second scan engine here, only the "who is due" decision.

Guardrails:
- per client: only clients with auto_scan_enabled, not archived, not prospects
- cadence: due once scan_cadence_days have passed since the latest score
  (the same date the /clients "Scan due" reminder uses); a client that has
  never been scored is due straight away
- never sub-daily: skipped if any scan was triggered in the last
  AUTO_SCAN_MIN_GAP_HOURS, whatever its status, or one is in progress
- spend: budget_service.check_budget right before each scan starts, so it
  sees the cost of the scans that ran earlier in the same stagger; a block
  alerts exactly like a blocked manual trigger
- staggered: at most AUTO_SCAN_MAX_PER_RUN per day, oldest-due first; the
  rest wait for the next day's run
"""
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Callable

import structlog
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.constants import (
    AUTO_SCAN_MAX_PER_RUN,
    AUTO_SCAN_MIN_GAP_HOURS,
    AUTO_SCAN_STAGGER_SECONDS,
    SCAN_PLATFORM_MULTI,
)
from app.core.time import utcnow
from app.models.activity_log import ActivityLog
from app.models.client import Client
from app.models.geo_score import GeoScore
from app.models.scan import Scan

logger = structlog.get_logger()

# (client_id, countdown_seconds) -> None. Injected so the service never
# imports Celery; the beat task passes start_scheduled_scan.apply_async.
Enqueue = Callable[[str, int], None]


@dataclass
class ScheduledRunPlan:
    queued: list[uuid.UUID] = field(default_factory=list)
    deferred: list[uuid.UUID] = field(default_factory=list)
    failed_to_queue: list[uuid.UUID] = field(default_factory=list)


def _eligible(query):
    return query.filter(
        Client.auto_scan_enabled.is_(True),
        Client.archived_at.is_(None),
        Client.is_prospect.is_(False),
    )


def _last_scored(client_ids: list[uuid.UUID], db: Session) -> dict[uuid.UUID, datetime]:
    if not client_ids:
        return {}
    return dict(
        db.query(GeoScore.client_id, func.max(GeoScore.computed_at))
        .filter(GeoScore.client_id.in_(client_ids))
        .group_by(GeoScore.client_id)
        .all()
    )


def _due_at(client: Client, last_scored: datetime | None) -> datetime:
    if last_scored is None:
        return datetime.min
    cadence = max(int(client.scan_cadence_days or 1), 1)  # never sub-daily
    return last_scored + timedelta(days=cadence)


def due_clients(db: Session, now: datetime | None = None) -> list[Client]:
    """Clients whose scheduled scan is due, oldest-due first."""
    now = now or utcnow()
    clients = _eligible(db.query(Client)).all()
    last = _last_scored([c.id for c in clients], db)
    due = [(c, _due_at(c, last.get(c.id))) for c in clients]
    due = [(c, at) for c, at in due if at <= now]
    due.sort(key=lambda item: item[1])
    return [c for c, _ in due]


def plan_scheduled_run(db: Session, enqueue: Enqueue, now: datetime | None = None) -> ScheduledRunPlan:
    """Queue a staggered start for each due client (at most AUTO_SCAN_MAX_PER_RUN)."""
    plan = ScheduledRunPlan()
    for client in due_clients(db, now):
        if len(plan.queued) >= AUTO_SCAN_MAX_PER_RUN:
            plan.deferred.append(client.id)
            continue
        countdown = len(plan.queued) * AUTO_SCAN_STAGGER_SECONDS
        try:
            enqueue(str(client.id), countdown)
        except Exception:
            logger.exception("scheduled_scan_enqueue_failed", client_id=str(client.id))
            plan.failed_to_queue.append(client.id)
            continue
        plan.queued.append(client.id)
    logger.info(
        "scheduled_scans_planned",
        queued=len(plan.queued),
        deferred=len(plan.deferred),
        failed_to_queue=len(plan.failed_to_queue),
    )
    return plan


def _recently_triggered(client_id: uuid.UUID, db: Session, now: datetime) -> bool:
    since = now - timedelta(hours=AUTO_SCAN_MIN_GAP_HOURS)
    return (
        db.query(Scan.id)
        .filter(Scan.client_id == client_id, Scan.triggered_at >= since)
        .first()
        is not None
    )


def begin_scheduled_scan(client_id: uuid.UUID, db: Session, now: datetime | None = None) -> uuid.UUID | None:
    """Re-check the guardrails and create the pending Scan row.

    Returns the new scan's id for the caller to run, or None when the client
    should not be scanned now (switched off, archived, no longer due, scanned
    recently, scan in progress, or over a spend cap).
    """
    from app.services import alert_service
    from app.services.budget_service import check_budget
    from app.services.scan_service import has_active_scan

    now = now or utcnow()
    client = _eligible(db.query(Client).filter(Client.id == client_id)).first()
    if client is None:
        logger.info("scheduled_scan_skipped", client_id=str(client_id), reason="not_eligible")
        return None
    last = _last_scored([client.id], db).get(client.id)
    if _due_at(client, last) > now:
        logger.info("scheduled_scan_skipped", client_id=str(client_id), reason="not_due")
        return None
    if has_active_scan(client.id, db) or _recently_triggered(client.id, db, now):
        logger.info("scheduled_scan_skipped", client_id=str(client_id), reason="recent_scan")
        return None
    budget = check_budget(client.id, db)
    if not budget.ok:
        alert_service.notify_budget_exceeded(client, budget, db)
        logger.info("scheduled_scan_skipped", client_id=str(client_id), reason="budget")
        return None

    scan = Scan(client_id=client.id, platform=SCAN_PLATFORM_MULTI)
    db.add(scan)
    when = "never scored before" if last is None else f"last scored {last:%d %b %Y}"
    db.add(ActivityLog(
        client_id=client.id,
        event_type="scan_scheduled",
        note=f"Scheduled scan started ({when}; set to every {client.scan_cadence_days} days).",
    ))
    db.commit()
    db.refresh(scan)
    return scan.id
