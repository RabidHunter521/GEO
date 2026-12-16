"""Plan gating in the client view (review move 17).

Basic hides competitor monitoring and the industry benchmark; Executive shows
everything; a client with no plan set is unchanged (shows everything)."""
import uuid

import pytest
from fastapi.testclient import TestClient

from app.core.constants import CLIENT_PLANS, PLAN_FEATURES
from app.main import app
from app.models.client import Client
from app.services.plan_service import plan_allows


def _client(db, *, plan=None, is_prospect=False):
    c = Client(
        id=uuid.uuid4(),
        name="Acme Dental",
        website="https://acmedental.com",
        industry="Dental",
        share_token=uuid.uuid4().hex,
        is_prospect=is_prospect,
        plan=plan,
    )
    db.add(c)
    db.commit()
    return c


@pytest.fixture
def tc(db):
    from app.api.v1.client_view import _view_rate_limit
    from app.core.database import get_db

    saved = dict(app.dependency_overrides)

    def fake_get_db():
        yield db

    app.dependency_overrides[get_db] = fake_get_db
    app.dependency_overrides[_view_rate_limit] = lambda: None
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(saved)


COMPETITOR_PATHS = ("/competitors", "/competitors/trends")
CONTENT_PLAN_PATHS = ("/roadmap", "/content-gaps", "/action-plan")


# ---- the mapping -------------------------------------------------------------

def test_every_plan_defines_every_feature():
    features = {f for flags in PLAN_FEATURES.values() for f in flags}
    assert set(PLAN_FEATURES) == set(CLIENT_PLANS)
    for plan in CLIENT_PLANS:
        assert set(PLAN_FEATURES[plan]) == features, plan


def test_no_plan_allows_everything(db):
    c = _client(db)
    for feature in PLAN_FEATURES["basic"]:
        assert plan_allows(c, feature)


def test_executive_allows_everything(db):
    c = _client(db, plan="executive")
    for feature in PLAN_FEATURES["executive"]:
        assert plan_allows(c, feature)


# ---- endpoints ---------------------------------------------------------------

@pytest.mark.parametrize("path", COMPETITOR_PATHS + ("/benchmarks",))
def test_basic_gets_uniform_404_for_gated_surfaces(db, tc, path):
    c = _client(db, plan="basic")
    res = tc.get(f"/api/v1/view/{c.share_token}{path}")
    assert res.status_code == 404
    assert res.json() == {"detail": "Not found"}


@pytest.mark.parametrize("plan", [None, "executive"])
@pytest.mark.parametrize("path", COMPETITOR_PATHS + ("/benchmarks",))
def test_executive_and_unset_still_get_gated_surfaces(db, tc, plan, path):
    c = _client(db, plan=plan)
    res = tc.get(f"/api/v1/view/{c.share_token}{path}")
    assert res.status_code == 200, res.text


@pytest.mark.parametrize("path", CONTENT_PLAN_PATHS)
def test_basic_keeps_the_content_plan(db, tc, path):
    c = _client(db, plan="basic")
    res = tc.get(f"/api/v1/view/{c.share_token}{path}")
    assert res.status_code == 200, res.text


def test_overview_flags_follow_the_plan(db, tc):
    basic = _client(db, plan="basic")
    executive = _client(db, plan="executive")
    unset = _client(db)
    prospect = _client(db, is_prospect=True)

    def overview(c):
        res = tc.get(f"/api/v1/view/{c.share_token}/overview")
        assert res.status_code == 200, res.text
        return res.json()

    assert overview(basic)["show_competitors"] is False
    assert overview(basic)["benchmark"] is None
    assert overview(executive)["show_competitors"] is True
    assert overview(unset)["show_competitors"] is True
    assert overview(prospect)["show_competitors"] is False


def test_overview_skips_benchmark_work_for_basic(db, tc, monkeypatch):
    calls = []
    monkeypatch.setattr(
        "app.api.v1.client_view.compute_industry_benchmark",
        lambda client, session: calls.append(client.id),
    )
    basic = _client(db, plan="basic")
    executive = _client(db, plan="executive")

    tc.get(f"/api/v1/view/{basic.share_token}/overview")
    tc.get(f"/api/v1/view/{executive.share_token}/overview")

    assert calls == [executive.id]


# ---- admin API ---------------------------------------------------------------

def test_admin_can_set_and_clear_the_plan(db):
    from app.schemas.client import ClientResponse, ClientUpdate

    assert ClientUpdate(plan="basic").plan == "basic"
    assert ClientUpdate(plan=None).model_dump(exclude_unset=True) == {"plan": None}
    with pytest.raises(ValueError):
        ClientUpdate(plan="premium")
    assert "plan" in ClientResponse.model_fields
