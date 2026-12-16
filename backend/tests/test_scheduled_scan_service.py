# backend/tests/test_scheduled_scan_service.py
"""Scheduled scans (CLAUDE.md §5): who is due, staggering, and the guardrails
re-checked when each queued scan starts."""
import uuid
from datetime import timedelta
from decimal import Decimal

import pytest

from app.core.constants import AUTO_SCAN_MAX_PER_RUN, AUTO_SCAN_STAGGER_SECONDS
from app.core.time import utcnow
from app.models.activity_log import ActivityLog
from app.models.client import Client
from app.models.geo_score import GeoScore
from app.models.scan import Scan
from app.services import scheduled_scan_service as svc
from app.services.budget_service import BudgetStatus


def _client(db, *, auto=True, cadence=30, archived=False, prospect=False, name="Acme"):
    client = Client(
        name=name,
        website=f"https://{uuid.uuid4().hex[:8]}.com",
        industry="software",
        auto_scan_enabled=auto,
        scan_cadence_days=cadence,
        archived_at=utcnow() if archived else None,
        is_prospect=prospect,
    )
    db.add(client)
    db.commit()
    return client


def _scored(db, client, days_ago):
    """A completed scan plus its score, computed days_ago."""
    when = utcnow() - timedelta(days=days_ago)
    scan = Scan(client_id=client.id, status="completed", triggered_at=when, completed_at=when)
    db.add(scan)
    db.flush()
    db.add(GeoScore(client_id=client.id, scan_id=scan.id, overall_score=50.0, computed_at=when))
    db.commit()


class _Recorder:
    def __init__(self, fail_for=()):
        self.calls: list[tuple[str, int]] = []
        self.fail_for = {str(c) for c in fail_for}

    def __call__(self, client_id, countdown):
        if client_id in self.fail_for:
            raise RuntimeError("broker down")
        self.calls.append((client_id, countdown))


# ---- who is due --------------------------------------------------------------

def test_off_by_default(db):
    client = Client(name="Default", website="https://d.com", industry="software")
    db.add(client)
    db.commit()
    assert client.auto_scan_enabled is False
    assert svc.due_clients(db) == []


def test_due_when_cadence_has_passed(db):
    due = _client(db, cadence=30, name="Due")
    _scored(db, due, days_ago=31)
    not_due = _client(db, cadence=30, name="NotDue")
    _scored(db, not_due, days_ago=10)

    assert [c.id for c in svc.due_clients(db)] == [due.id]


def test_never_scored_is_due_straight_away(db):
    client = _client(db)
    assert [c.id for c in svc.due_clients(db)] == [client.id]


def test_switched_off_archived_and_prospects_are_skipped(db):
    for kwargs in ({"auto": False}, {"archived": True}, {"prospect": True}):
        _client(db, **kwargs)
    assert svc.due_clients(db) == []


def test_oldest_due_first(db):
    newer = _client(db, cadence=7, name="Newer")
    _scored(db, newer, days_ago=8)
    older = _client(db, cadence=7, name="Older")
    _scored(db, older, days_ago=40)
    never = _client(db, cadence=7, name="Never")

    assert [c.id for c in svc.due_clients(db)] == [never.id, older.id, newer.id]


def test_cadence_below_one_day_is_treated_as_daily(db):
    client = _client(db, cadence=0)
    _scored(db, client, days_ago=0.5)
    assert svc.due_clients(db) == []


# ---- the daily run -----------------------------------------------------------

def test_plan_staggers_queued_starts(db):
    clients = [_client(db, name=f"C{i}") for i in range(3)]
    enqueue = _Recorder()

    plan = svc.plan_scheduled_run(db, enqueue)

    assert [countdown for _, countdown in enqueue.calls] == [
        0, AUTO_SCAN_STAGGER_SECONDS, 2 * AUTO_SCAN_STAGGER_SECONDS,
    ]
    assert set(plan.queued) == {c.id for c in clients}
    # Planning creates no Scan rows, so the stale-scan reaper can't fail a
    # scan that is still waiting for its turn.
    assert db.query(Scan).count() == 0


def test_stagger_fits_inside_broker_redelivery_window():
    # Redis redelivers an unacked countdown task after one hour.
    assert AUTO_SCAN_STAGGER_SECONDS * (AUTO_SCAN_MAX_PER_RUN - 1) < 3600


def test_plan_defers_beyond_daily_cap(db):
    for i in range(AUTO_SCAN_MAX_PER_RUN + 2):
        _client(db, name=f"C{i}")
    enqueue = _Recorder()

    plan = svc.plan_scheduled_run(db, enqueue)

    assert len(plan.queued) == AUTO_SCAN_MAX_PER_RUN
    assert len(plan.deferred) == 2
    assert len(enqueue.calls) == AUTO_SCAN_MAX_PER_RUN


def test_plan_keeps_going_when_one_enqueue_fails(db):
    bad = _client(db, name="Bad")
    good = _client(db, name="Good")
    enqueue = _Recorder(fail_for=[bad.id])

    plan = svc.plan_scheduled_run(db, enqueue)

    assert plan.failed_to_queue == [bad.id]
    assert plan.queued == [good.id]
    assert enqueue.calls == [(str(good.id), 0)]


# ---- starting one scheduled scan --------------------------------------------

def test_begin_creates_pending_scan_and_activity(db):
    client = _client(db, cadence=14)
    _scored(db, client, days_ago=20)

    scan_id = svc.begin_scheduled_scan(client.id, db)

    scan = db.get(Scan, scan_id)
    assert scan.status == "pending"
    assert scan.client_id == client.id
    log = db.query(ActivityLog).filter_by(client_id=client.id, event_type="scan_scheduled").one()
    assert "every 14 days" in log.note


def test_begin_skips_when_switched_off_since_planning(db):
    client = _client(db)
    client.auto_scan_enabled = False
    db.commit()
    assert svc.begin_scheduled_scan(client.id, db) is None
    assert db.query(Scan).count() == 0


def test_begin_skips_when_scanned_since_planning(db):
    client = _client(db)
    # A manual scan was triggered (and finished) in the meantime.
    db.add(Scan(client_id=client.id, status="failed", triggered_at=utcnow() - timedelta(hours=2)))
    db.commit()

    assert svc.begin_scheduled_scan(client.id, db) is None
    assert db.query(Scan).filter_by(client_id=client.id).count() == 1


def test_begin_skips_when_scan_in_progress(db):
    client = _client(db)
    db.add(Scan(client_id=client.id, status="running"))
    db.commit()
    assert svc.begin_scheduled_scan(client.id, db) is None


def test_begin_skips_and_alerts_when_over_budget(db, monkeypatch):
    client = _client(db)
    blocked = BudgetStatus(
        ok=False,
        reason="Global daily spend cap reached",
        client_spend=Decimal("0"),
        global_spend=Decimal("10"),
        client_cap=0.0,
        global_cap=10.0,
    )
    alerts = []
    monkeypatch.setattr("app.services.budget_service.check_budget", lambda cid, session: blocked)
    monkeypatch.setattr(
        "app.services.alert_service.notify_budget_exceeded",
        lambda c, status, session: alerts.append((c.id, status.reason)),
    )

    assert svc.begin_scheduled_scan(client.id, db) is None
    assert alerts == [(client.id, "Global daily spend cap reached")]
    assert db.query(Scan).count() == 0


@pytest.mark.parametrize("days_ago, expect_scan", [(29, False), (31, True)])
def test_begin_rechecks_due_date(db, days_ago, expect_scan):
    client = _client(db, cadence=30)
    _scored(db, client, days_ago=days_ago)
    assert (svc.begin_scheduled_scan(client.id, db) is not None) is expect_scan
