"""Daily GA4 AI-referral sync across clients (review move 13)."""
from datetime import date
from unittest.mock import patch

from app.core.constants import GA4_SERVICE_ACCOUNT_ENV
from app.core.time import utcnow
from app.models.ai_traffic_snapshot import AiTrafficSnapshot
from app.models.client import Client
from app.services.ga4_traffic_service import (
    Ga4SyncError,
    SyncReport,
    clients_due_for_ga4_sync,
    sync_all_clients_traffic,
)

ROWS = [("202612", "chatgpt.com", 40), ("202612", "google", 900)]


def _client(db, name, prop="123", archived=False, prospect=False):
    c = Client(name=name, website=f"https://{name}.my", industry="x",
               ga4_property_id=prop, is_prospect=prospect)
    if archived:
        c.archived_at = utcnow()
    db.add(c)
    db.commit()
    return c


def test_only_active_clients_with_a_property_are_due(db):
    keep = _client(db, "keep")
    prospect = _client(db, "prospect", prospect=True)
    _client(db, "none", prop=None)
    _client(db, "blank", prop="")
    _client(db, "gone", archived=True)
    due = {c.id for c in clients_due_for_ga4_sync(db)}
    assert due == {keep.id, prospect.id}


def test_does_nothing_when_service_account_missing(db, monkeypatch):
    _client(db, "a")
    monkeypatch.delenv(GA4_SERVICE_ACCOUNT_ENV, raising=False)
    calls = []
    report = sync_all_clients_traffic(db, sync=lambda cid, d: calls.append(cid))
    assert report.unconfigured is True
    assert calls == []
    assert report.as_dict() == {"unconfigured": True, "synced": 0, "failed": 0}


def test_syncs_each_client_and_writes_snapshots(db, monkeypatch):
    monkeypatch.setenv(GA4_SERVICE_ACCOUNT_ENV, "{}")
    a = _client(db, "a")
    b = _client(db, "b")
    with patch("app.services.ga4_traffic_service._fetch_rows", return_value=ROWS):
        report = sync_all_clients_traffic(db)
    assert set(report.synced) == {a.id, b.id}
    assert report.failed == []
    snaps = db.query(AiTrafficSnapshot).all()
    assert len(snaps) == 2
    assert all(s.source == "ga4" and s.ai_visitors == 40 for s in snaps)
    assert all(s.period == date(2026, 12, 1) for s in snaps)


def test_one_failing_property_does_not_stop_the_rest(db, monkeypatch):
    monkeypatch.setenv(GA4_SERVICE_ACCOUNT_ENV, "{}")
    bad = _client(db, "bad", prop="111")
    good = _client(db, "good", prop="222")

    def fetch(prop, months_back):
        if prop == "111":
            raise Ga4SyncError("permission denied")
        return ROWS

    with patch("app.services.ga4_traffic_service._fetch_rows", side_effect=fetch):
        report = sync_all_clients_traffic(db)
    assert report.failed == [bad.id]
    assert report.synced == [good.id]
    assert db.query(AiTrafficSnapshot).filter_by(client_id=good.id).count() == 1
    assert db.query(AiTrafficSnapshot).filter_by(client_id=bad.id).count() == 0


def test_unexpected_crash_is_counted_and_run_continues(db, monkeypatch):
    monkeypatch.setenv(GA4_SERVICE_ACCOUNT_ENV, "{}")
    first = _client(db, "first")
    second = _client(db, "second")
    seen = []

    def sync(cid, d):
        seen.append(cid)
        if cid == first.id:
            raise RuntimeError("boom")
        return SyncReport(synced_periods=[date(2026, 12, 1)])

    report = sync_all_clients_traffic(db, sync=sync)
    assert seen == [first.id, second.id]
    assert report.failed == [first.id]
    assert report.synced == [second.id]


def test_manual_rows_survive_the_daily_sync(db, monkeypatch):
    monkeypatch.setenv(GA4_SERVICE_ACCOUNT_ENV, "{}")
    c = _client(db, "a")
    db.add(AiTrafficSnapshot(client_id=c.id, period=date(2026, 12, 1),
                             ai_visitors=7, source="manual"))
    db.commit()
    with patch("app.services.ga4_traffic_service._fetch_rows", return_value=ROWS):
        report = sync_all_clients_traffic(db)
    snap = db.query(AiTrafficSnapshot).one()
    assert (snap.ai_visitors, snap.source) == (7, "manual")
    assert report.synced == [c.id]


def test_daily_beat_entry_points_at_the_task():
    from workers.celery_app import celery_app

    entry = celery_app.conf.beat_schedule["ga4-traffic-sync-daily-7pm-utc"]
    assert entry["task"] == "workers.tasks.traffic_tasks.sync_all_ga4_traffic"
    assert "workers.tasks.traffic_tasks" in celery_app.conf.include
