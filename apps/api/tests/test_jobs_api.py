import uuid

from tests.conftest import Api
from tests.test_resumes_api import email


async def test_jobs_require_identity(api: Api) -> None:
    assert (await api.client_for(None).get("/api/v1/jobs")).status_code == 401


async def test_list_jobs_hybrid_search_with_filters(api: Api, demo_index) -> None:
    c = api.client_for(email())
    r = await c.get(
        "/api/v1/jobs",
        params={"q": "react frontend developer", "employment_type": "full_time", "page_size": 5},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["page"] == 1 and body["page_size"] == 5 and body["total"] >= 5
    assert len(body["items"]) == 5
    assert body["latency_ms"] > 0
    item = body["items"][0]
    assert {"id", "title", "company", "snippet", "is_demo", "score", "required_skills"} <= set(item)
    assert "description" not in item  # list view only carries a snippet
    assert all(i["employment_type"] == "full_time" for i in body["items"])
    assert all(i["is_demo"] is True for i in body["items"])


async def test_post_search_accepts_structured_filters(api: Api, demo_index) -> None:
    c = api.client_for(email())
    r = await c.post(
        "/api/v1/jobs/search",
        json={"query": "data pipelines", "filters": {"location": "Pune"}, "mode": "hybrid", "page_size": 10},
    )
    assert r.status_code == 200
    assert all(i["city"] == "Pune" for i in r.json()["items"])


async def test_job_detail_includes_description(api: Api, demo_index) -> None:
    c = api.client_for(email())
    items = (await c.get("/api/v1/jobs", params={"page_size": 50})).json()["items"]
    first = next(i for i in items if i["is_demo"])
    r = await c.get(f"/api/v1/jobs/{first['id']}")
    assert r.status_code == 200
    d = r.json()
    assert d["id"] == first["id"]
    assert d["description"].startswith("[DEMONSTRATION LISTING")
    assert d["is_demo"] is True


async def test_job_detail_404_for_unknown(api: Api, demo_index) -> None:
    r = await api.client_for(email()).get(f"/api/v1/jobs/{uuid.uuid4()}")
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "not_found"


async def test_page_size_is_bounded(api: Api, demo_index) -> None:
    r = await api.client_for(email()).get("/api/v1/jobs", params={"page_size": 500})
    assert r.status_code == 422


async def test_invalid_filter_value_rejected(api: Api, demo_index) -> None:
    r = await api.client_for(email()).get("/api/v1/jobs", params={"work_mode": "moon"})
    assert r.status_code == 422


async def test_rerank_unavailable_when_disabled_in_config(api: Api, demo_index) -> None:
    r = await api.client_for(email()).post("/api/v1/jobs/search", json={"query": "python", "rerank": True})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "rerank_unavailable"


async def test_list_items_carry_match_score_for_the_user(api: Api, demo_index) -> None:
    c = api.client_for(email())
    await c.put("/api/v1/profile", json={"experience_level": "junior", "skills": [{"name": "Python"}, {"name": "FastAPI"}],
                                         "experience": [], "education": [], "career_interests": ["backend engineer"]})  # fmt: skip
    items = (await c.get("/api/v1/jobs", params={"q": "backend engineer python", "page_size": 10})).json()["items"]
    assert all(isinstance(i["match_score"], int) and 0 <= i["match_score"] <= 100 for i in items)
    assert all("excluded" in i for i in items)
    assert len({i["match_score"] for i in items}) > 1  # actually computed per job, not a constant


async def test_excluded_jobs_are_flagged_with_zero_score(api: Api, demo_index) -> None:
    c = api.client_for(email())
    await c.put(
        "/api/v1/preferences", json={"preferences": [{"key": "excluded_companies", "value": ["Northwind Demo Labs"]}]}
    )
    items = (await c.get("/api/v1/jobs", params={"page_size": 50})).json()["items"]
    hit = [i for i in items if i["company"] == "Northwind Demo Labs"]
    assert hit and all(i["excluded"] is True and i["match_score"] == 0 for i in hit)
