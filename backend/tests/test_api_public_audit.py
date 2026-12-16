"""API contract for the public free AI visibility check."""
import uuid
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.api.v1 import public_audit
from app.core.time import utcnow
from app.main import app
from app.models.free_audit import FreeAudit
from app.services import free_audit_service as service

BODY = {
    "website": "tandental.com.my",
    "business_name": "Tan Dental",
    "industry": "dental clinic",
    "location": "Bangsar",
}


@pytest.fixture
def queued(monkeypatch):
    ids = []
    monkeypatch.setattr(public_audit, "_enqueue", lambda audit_id: ids.append(audit_id))
    return ids


@pytest.fixture
def api(db, monkeypatch):
    from app.core.database import get_db

    monkeypatch.setattr(service.settings, "FREE_AUDIT_ENABLED", True)
    monkeypatch.setattr(service.settings, "FREE_AUDIT_DAILY_LIMIT", 20)
    monkeypatch.setattr(service.settings, "FREE_AUDIT_DAILY_USD", 2.5)

    def fake_get_db():
        yield db

    app.dependency_overrides[get_db] = fake_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_hidden_when_disabled(api, monkeypatch, queued):
    monkeypatch.setattr(service.settings, "FREE_AUDIT_ENABLED", False)
    assert api.post("/api/v1/public/audit", json=BODY).status_code == 404
    assert api.get(f"/api/v1/public/audit/{uuid.uuid4()}").status_code == 404
    assert queued == []


def test_start_needs_no_credential_and_queues_once(api, queued, db):
    res = api.post("/api/v1/public/audit", json=BODY)
    assert res.status_code == 202
    assert res.headers["X-Robots-Tag"] == "noindex, nofollow"
    audit_id = uuid.UUID(res.json()["id"])
    assert queued == [audit_id]

    again = api.post("/api/v1/public/audit", json=BODY)
    assert uuid.UUID(again.json()["id"]) == audit_id
    assert queued == [audit_id]


def test_honeypot_gets_a_fake_success(api, queued, db):
    res = api.post("/api/v1/public/audit", json={**BODY, "company_fax": "123"})
    assert res.status_code == 202
    assert queued == []
    assert db.query(FreeAudit).count() == 0
    assert api.get(f"/api/v1/public/audit/{res.json()['id']}").status_code == 404


def test_bad_input_is_422(api, queued):
    res = api.post("/api/v1/public/audit", json={**BODY, "industry": "dentist {x}"})
    assert res.status_code == 422
    assert queued == []


def test_cap_reached_is_503_without_reason(api, queued, monkeypatch):
    monkeypatch.setattr(service.settings, "FREE_AUDIT_DAILY_LIMIT", 0)
    res = api.post("/api/v1/public/audit", json=BODY)
    assert res.status_code == 503
    assert "limit" not in res.json()["detail"].lower()
    assert queued == []


def test_enqueue_failure_marks_failed(api, db, monkeypatch):
    def boom(_):
        raise RuntimeError("redis down")

    monkeypatch.setattr(public_audit, "_enqueue", boom)
    res = api.post("/api/v1/public/audit", json=BODY)
    assert res.status_code == 503
    assert db.query(FreeAudit).one().status == "failed"


def test_poll_returns_only_seen_flags(api, db, queued):
    audit_id = api.post("/api/v1/public/audit", json=BODY).json()["id"]
    audit = db.get(FreeAudit, uuid.UUID(audit_id))
    audit.status = "completed"
    audit.results = [
        {"platform": "gemini", "question": "Best dental clinic in Bangsar", "seen": True},
        {"platform": "gemini", "question": "Most trusted dental clinic in Bangsar", "seen": False},
    ]
    audit.seen_count, audit.question_count = 1, 2
    db.commit()

    body = api.get(f"/api/v1/public/audit/{audit_id}").json()
    assert body["status"] == "completed"
    assert body["score"] == 50
    assert set(body) == {
        "id", "status", "business_name", "questions", "seen_count", "question_count", "score"
    }
    assert body["questions"][0] == {
        "platform": "gemini", "question": "Best dental clinic in Bangsar", "seen": True
    }


def test_unknown_or_malformed_id_is_404_or_422(api):
    assert api.get(f"/api/v1/public/audit/{uuid.uuid4()}").status_code == 404
    assert api.get("/api/v1/public/audit/not-a-uuid").status_code == 422


def test_stuck_check_reads_as_failed(api, db, queued):
    audit_id = api.post("/api/v1/public/audit", json=BODY).json()["id"]
    audit = db.get(FreeAudit, uuid.UUID(audit_id))
    audit.created_at = utcnow() - timedelta(minutes=30)
    db.commit()
    assert api.get(f"/api/v1/public/audit/{audit_id}").json()["status"] == "failed"
