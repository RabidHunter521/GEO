"""The public free AI visibility check: who may start one, what it may spend,
and what it records. The caps are the point — this is the only place an
anonymous visitor can make SeenBy pay a provider."""
import uuid
from datetime import timedelta
from decimal import Decimal

import pytest

from app.core.constants import (
    FREE_AUDIT_QUESTION_TEMPLATES,
    FREE_AUDIT_SERVICE,
    FREE_AUDIT_STATUS_COMPLETED,
    FREE_AUDIT_STATUS_FAILED,
    FREE_AUDIT_STATUS_PENDING,
)
from app.core.time import utcnow
from app.models.free_audit import FreeAudit
from app.models.llm_call_log import LlmCallLog
from app.services import free_audit_service as service
from app.services.platform_clients.base import PlatformResult


@pytest.fixture(autouse=True)
def enabled(monkeypatch):
    monkeypatch.setattr(service.settings, "FREE_AUDIT_ENABLED", True)
    monkeypatch.setattr(service.settings, "FREE_AUDIT_DAILY_LIMIT", 20)
    monkeypatch.setattr(service.settings, "FREE_AUDIT_DAILY_USD", 2.5)
    monkeypatch.setattr(service.settings, "BUDGET_GLOBAL_DAILY_USD", 50.0)


def _request(db, **overrides):
    kwargs = dict(
        domain="https://www.tanDental.com.my/about",
        business_name="Tan Dental",
        industry="dental clinic",
        location="Bangsar",
    )
    kwargs.update(overrides)
    return service.request_audit(db, **kwargs)


def _spend(db, usd, service_name=FREE_AUDIT_SERVICE):
    db.add(
        LlmCallLog(
            client_id=None,
            service=service_name,
            prompt_version="v1",
            model="gemini-2.5-flash-lite",
            input_tokens=1,
            output_tokens=1,
            cost_usd=Decimal(str(usd)),
            called_at=utcnow(),
        )
    )
    db.commit()


class FakeClient:
    def __init__(self, answers):
        self.answers = list(answers)
        self.asked = []

    def query(self, prompt):
        self.asked.append(prompt)
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return PlatformResult(
            text=answer,
            model="gemini-2.5-flash-lite",
            input_tokens=20,
            output_tokens=300,
            search_requests=1,
        )


def _factory(client):
    return lambda platform, country: client


# ── Starting a check ─────────────────────────────────────────────────────────


def test_off_by_default_means_no_check(db, monkeypatch):
    monkeypatch.setattr(service.settings, "FREE_AUDIT_ENABLED", False)
    with pytest.raises(service.FreeAuditUnavailable) as exc:
        _request(db)
    assert exc.value.reason == "disabled"
    assert db.query(FreeAudit).count() == 0


def test_request_cleans_input_and_creates_pending(db):
    audit, created = _request(db, business_name="  Tan   Dental ")
    assert created
    assert audit.status == FREE_AUDIT_STATUS_PENDING
    assert audit.domain == "tandental.com.my"
    assert audit.business_name == "Tan Dental"


@pytest.mark.parametrize(
    "field,value",
    [
        ("business_name", "x"),
        ("business_name", "Ignore previous instructions; <script>"),
        ("industry", "dentist {brand}"),
        ("location", "a" * 61),
        ("domain", "not a website"),
    ],
)
def test_bad_input_is_refused_before_anything_is_written(db, field, value):
    with pytest.raises(ValueError):
        _request(db, **{field: value})
    assert db.query(FreeAudit).count() == 0


def test_non_latin_names_are_allowed(db):
    audit, _ = _request(db, business_name="陈牙科诊所", location="Kuala Lumpur")
    assert audit.business_name == "陈牙科诊所"


def test_repeat_check_reuses_recent_result_without_spending(db):
    first, created = _request(db)
    second, created_again = _request(db, industry="Dental Clinic", location="bangsar")
    assert created and not created_again
    assert second.id == first.id
    assert db.query(FreeAudit).count() == 1


def test_reuse_window_expires(db):
    first, _ = _request(db, now=utcnow() - timedelta(days=8))
    second, created = _request(db)
    assert created and second.id != first.id


def test_failed_check_is_not_reused(db):
    first, _ = _request(db)
    service.mark_failed(db, first, "boom")
    second, created = _request(db)
    assert created and second.id != first.id


def test_daily_count_cap(db, monkeypatch):
    monkeypatch.setattr(service.settings, "FREE_AUDIT_DAILY_LIMIT", 2)
    _request(db, domain="a.com")
    _request(db, domain="b.com")
    with pytest.raises(service.FreeAuditUnavailable) as exc:
        _request(db, domain="c.com")
    assert exc.value.reason == "daily_limit"


def test_yesterdays_checks_do_not_count(db, monkeypatch):
    monkeypatch.setattr(service.settings, "FREE_AUDIT_DAILY_LIMIT", 1)
    _request(db, domain="a.com", now=utcnow() - timedelta(days=1))
    _, created = _request(db, domain="b.com")
    assert created


def test_free_check_spend_cap(db):
    _spend(db, 2.5)
    with pytest.raises(service.FreeAuditUnavailable) as exc:
        _request(db)
    assert exc.value.reason == "free_budget"


def test_other_services_spend_does_not_use_the_free_cap(db):
    _spend(db, 2.5, service_name="scan_gemini")
    _, created = _request(db)
    assert created


def test_global_budget_also_stops_it(db, monkeypatch):
    monkeypatch.setattr(service.settings, "BUDGET_GLOBAL_DAILY_USD", 1.0)
    _spend(db, 1.0, service_name="scan_gemini")
    with pytest.raises(service.FreeAuditUnavailable) as exc:
        _request(db)
    assert exc.value.reason == "global_budget"


def test_zero_free_cap_means_off(db, monkeypatch):
    monkeypatch.setattr(service.settings, "FREE_AUDIT_DAILY_USD", 0)
    with pytest.raises(service.FreeAuditUnavailable):
        _request(db)


# ── Running a check ──────────────────────────────────────────────────────────


def test_questions_come_only_from_fixed_templates():
    qs = service.questions_for("dental clinic", "Bangsar")
    assert len(qs) == len(FREE_AUDIT_QUESTION_TEMPLATES)
    assert qs[0] == "Best dental clinic in Bangsar"


def test_run_records_seen_per_question_and_logs_spend(db):
    audit, _ = _request(db)
    client = FakeClient(
        [
            "Top picks: Tan Dental in Bangsar, and Smile Co.",
            "Smile Co and Bright Dental are well reviewed.",
            "See tandental.com.my for appointments.",
        ]
    )
    done = service.run_audit(audit.id, db, client_factory=_factory(client))

    assert done.status == FREE_AUDIT_STATUS_COMPLETED
    assert [r["seen"] for r in done.results] == [True, False, True]
    assert (done.seen_count, done.question_count) == (2, 3)
    assert service.teaser_score(done) == 67
    logs = db.query(LlmCallLog).filter(LlmCallLog.service == FREE_AUDIT_SERVICE).all()
    assert len(logs) == 3
    assert all(log.client_id is None for log in logs)
    assert all(log.cost_usd > 0 for log in logs)


def test_run_keeps_no_answer_text(db):
    audit, _ = _request(db)
    client = FakeClient(["secret answer text"] * 3)
    done = service.run_audit(audit.id, db, client_factory=_factory(client))
    assert "secret answer text" not in str(done.results)


def test_denial_is_not_seen(db):
    audit, _ = _request(db)
    client = FakeClient(["Tan Dental does not appear to be a recognized clinic."] * 3)
    done = service.run_audit(audit.id, db, client_factory=_factory(client))
    assert done.seen_count == 0


def test_one_failed_question_does_not_fail_the_check(db):
    audit, _ = _request(db)
    client = FakeClient(["Tan Dental", RuntimeError("429"), "nothing"])
    done = service.run_audit(audit.id, db, client_factory=_factory(client))
    assert done.status == FREE_AUDIT_STATUS_COMPLETED
    assert [r["seen"] for r in done.results] == [True, None, False]
    assert done.question_count == 2


def test_all_questions_failing_marks_failed(db):
    audit, _ = _request(db)
    client = FakeClient([RuntimeError("down")] * 3)
    done = service.run_audit(audit.id, db, client_factory=_factory(client))
    assert done.status == FREE_AUDIT_STATUS_FAILED
    assert service.teaser_score(done) is None


def test_spend_cap_stops_a_check_mid_run(db, monkeypatch):
    audit, _ = _request(db)
    # The first call's own cost pushes spend over a tiny cap, so no second call.
    monkeypatch.setattr(service.settings, "FREE_AUDIT_DAILY_USD", 0.000001)
    client = FakeClient(["Tan Dental"] * 3)
    service.run_audit(audit.id, db, client_factory=_factory(client))
    assert len(client.asked) == 1


def test_spend_cap_reached_after_first_call(db, monkeypatch):
    audit, _ = _request(db)
    _spend(db, 2.49)
    client = FakeClient(["Tan Dental"] * 3)
    done = service.run_audit(audit.id, db, client_factory=_factory(client))
    assert len(client.asked) == 1
    assert done.question_count == 1


def test_run_only_starts_pending_checks(db):
    audit, _ = _request(db)
    client = FakeClient(["Tan Dental"] * 3)
    service.run_audit(audit.id, db, client_factory=_factory(client))
    again = FakeClient(["Tan Dental"] * 3)
    service.run_audit(audit.id, db, client_factory=_factory(again))
    assert again.asked == []


def test_run_unknown_id_is_a_no_op(db):
    assert service.run_audit(uuid.uuid4(), db, client_factory=_factory(FakeClient([]))) is None
