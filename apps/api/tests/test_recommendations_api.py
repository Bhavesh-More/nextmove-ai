from tests.conftest import Api
from tests.test_resumes_api import email

PROFILE = {
    "headline": "Backend developer",
    "experience_level": "junior",
    "career_interests": ["backend engineer"],
    "skills": [{"name": n} for n in ["Python", "FastAPI", "PostgreSQL", "Docker", "REST"]],
    "experience": [], "education": [], "certifications": [], "projects": [],
}  # fmt: skip


async def setup_user(api: Api, prefs: list[dict] | None = None):
    c = api.client_for(email())
    assert (await c.put("/api/v1/profile", json=PROFILE)).status_code == 200
    if prefs:
        assert (await c.put("/api/v1/preferences", json={"preferences": prefs})).status_code == 200
    return c


async def test_recommendations_ranked_with_breakdown(api: Api, demo_index) -> None:
    c = await setup_user(api)
    r = await c.get("/api/v1/recommendations", params={"page_size": 10})
    assert r.status_code == 200
    body = r.json()
    items = body["items"]
    assert len(items) == 10 and body["total"] >= 10
    scores = [i["match"]["overall_score"] for i in items]
    assert scores == sorted(scores, reverse=True)
    top = items[0]
    m = top["match"]
    assert {"overall_score", "skills_score", "experience_score", "preference_score",
            "strengths", "gaps", "uncertainties", "explanation"} <= set(m)  # fmt: skip
    assert all(line["evidence"] for line in m["explanation"])
    families = [demo_index.role_family.get(i["job"]["external_id"]) for i in items[:5]]
    assert families.count("backend") >= 3, families


async def test_recommendations_are_deterministic(api: Api, demo_index) -> None:
    c = await setup_user(api)
    a = (await c.get("/api/v1/recommendations")).json()
    b = (await c.get("/api/v1/recommendations")).json()
    assert [i["job"]["id"] for i in a["items"]] == [i["job"]["id"] for i in b["items"]]
    assert [i["match"]["overall_score"] for i in a["items"]] == [i["match"]["overall_score"] for i in b["items"]]


async def test_excluded_company_never_recommended(api: Api, demo_index) -> None:
    c = await setup_user(api, [{"key": "excluded_companies", "value": ["Northwind Demo Labs"]}])
    items = (await c.get("/api/v1/recommendations", params={"page_size": 50})).json()["items"]
    assert items and all(i["job"]["company"] != "Northwind Demo Labs" for i in items)
    assert all(not i["match"]["excluded"] for i in items)


async def test_preferences_change_ranking(api: Api, demo_index) -> None:
    c = await setup_user(api, [{"key": "work_modes", "value": ["remote"]}])
    items = (await c.get("/api/v1/recommendations", params={"page_size": 5})).json()["items"]
    plain = await setup_user(api)
    base = (await plain.get("/api/v1/recommendations", params={"page_size": 5})).json()["items"]
    assert [i["job"]["id"] for i in items] != [i["job"]["id"] for i in base]


async def test_match_for_single_job(api: Api, demo_index) -> None:
    c = await setup_user(api, [{"key": "excluded_companies", "value": ["Northwind Demo Labs"]}])
    jobs = (await c.get("/api/v1/jobs", params={"page_size": 50})).json()["items"]
    target = next(j for j in jobs if j["company"] == "Northwind Demo Labs")
    r = await c.get(f"/api/v1/jobs/{target['id']}/match")
    assert r.status_code == 200
    assert r.json()["excluded"] is True and r.json()["overall_score"] == 0
    assert r.json()["exclusion_reasons"]


async def test_recommendations_work_for_empty_profile(api: Api, demo_index) -> None:
    r = await api.client_for(email()).get("/api/v1/recommendations")
    assert r.status_code == 200
    items = r.json()["items"]
    assert items
    assert any("experience level" in u["text"].lower() for u in items[0]["match"]["uncertainties"])


async def test_recommendations_require_identity(api: Api) -> None:
    assert (await api.client_for(None).get("/api/v1/recommendations")).status_code == 401
