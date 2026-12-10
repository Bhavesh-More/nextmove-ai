from datetime import UTC, datetime, timedelta

import pytest

from app.database.session import make_engine, make_session_factory
from app.services.preferences import PreferenceError, PreferenceService
from tests.conftest import TEST_DB, Api
from tests.test_resumes_api import email

T0 = datetime(2026, 5, 1, tzinfo=UTC)


async def user_id(api: Api, mail: str):
    c = api.client_for(mail)
    await c.get("/api/v1/profile")
    from sqlalchemy import select

    from app.models import User

    async with api.app.state.session_factory() as s:
        return (await s.execute(select(User.id).where(User.email == mail))).scalar_one()


@pytest.fixture
async def svc(migrated_db):
    engine = make_engine(TEST_DB)
    yield PreferenceService(make_session_factory(engine))
    await engine.dispose()


async def test_explicit_beats_inferred_and_inferred_cannot_override(api: Api, svc) -> None:
    uid = await user_id(api, email())
    a = await svc.apply(uid, "work_modes", ["remote"], explicit=False, source="agent", confidence=0.6, now=T0)
    assert a.applied
    b = await svc.apply(uid, "work_modes", ["hybrid"], explicit=True, source="ui", now=T0 + timedelta(hours=1))
    assert b.applied and b.preference.value == ["hybrid"] and b.preference.explicit
    c = await svc.apply(
        uid,
        "work_modes",
        ["onsite"],
        explicit=False,
        source="agent",
        confidence=0.9,
        now=T0 + timedelta(hours=2),
    )
    assert not c.applied and "explicit" in c.reason
    assert (await svc.get_all(uid))["work_modes"].value == ["hybrid"]


async def test_newest_explicit_wins(api: Api, svc) -> None:
    uid = await user_id(api, email())
    await svc.apply(uid, "salary_min", 800000, explicit=True, source="agent", now=T0)
    r = await svc.apply(uid, "salary_min", 1200000, explicit=True, source="agent", now=T0 + timedelta(days=1))
    assert r.applied
    prefs = await svc.get_all(uid)
    assert prefs["salary_min"].value == 1200000
    assert prefs["salary_min"].created_at <= prefs["salary_min"].updated_at


async def test_newer_inferred_replaces_older_inferred(api: Api, svc) -> None:
    uid = await user_id(api, email())
    await svc.apply(uid, "preferred_roles", ["data analyst"], explicit=False, source="agent", confidence=0.5, now=T0)
    r = await svc.apply(
        uid,
        "preferred_roles",
        ["ml engineer"],
        explicit=False,
        source="agent",
        confidence=0.7,
        now=T0 + timedelta(hours=1),
    )
    assert r.applied
    pref = (await svc.get_all(uid))["preferred_roles"]
    assert pref.value == ["ml engineer"] and pref.confidence == 0.7 and not pref.explicit


async def test_validation_rejects_bad_key_and_value(api: Api, svc) -> None:
    uid = await user_id(api, email())
    with pytest.raises(PreferenceError):
        await svc.apply(uid, "favourite_colour", "green", explicit=True, source="ui")
    with pytest.raises(PreferenceError):
        await svc.apply(uid, "salary_min", -5, explicit=True, source="ui")
    with pytest.raises(PreferenceError):
        await svc.apply(uid, "work_modes", ["moon"], explicit=True, source="ui")


async def test_preferences_persist_across_new_service_instances(api: Api, svc, migrated_db) -> None:
    uid = await user_id(api, email())
    await svc.apply(uid, "preferred_locations", ["Pune"], explicit=True, source="ui")
    engine = make_engine(TEST_DB)
    try:
        fresh = PreferenceService(make_session_factory(engine))
        assert (await fresh.get_all(uid))["preferred_locations"].value == ["Pune"]
    finally:
        await engine.dispose()


async def test_preferences_api_roundtrip_and_isolation(api: Api) -> None:
    a, b = api.client_for(email()), api.client_for(email())
    r = await a.put(
        "/api/v1/preferences",
        json={"preferences": [
            {"key": "work_modes", "value": ["remote"]},
            {"key": "salary_min", "value": 900000},
            {"key": "excluded_companies", "value": ["Acme"]},
        ]},
    )  # fmt: skip
    assert r.status_code == 200
    assert all(x["applied"] for x in r.json()["results"])
    got = (await a.get("/api/v1/preferences")).json()["items"]
    by_key = {i["key"]: i for i in got}
    assert by_key["work_modes"]["value"] == ["remote"]
    assert by_key["work_modes"]["explicit"] is True and by_key["work_modes"]["source"] == "ui"
    assert (await b.get("/api/v1/preferences")).json()["items"] == []


async def test_preferences_api_rejects_invalid(api: Api) -> None:
    r = await api.client_for(email()).put(
        "/api/v1/preferences", json={"preferences": [{"key": "salary_min", "value": "lots"}]}
    )
    assert r.status_code == 422
