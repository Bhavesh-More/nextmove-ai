import uuid

from tests.conftest import Api
from tests.test_resumes_api import email


async def first_job_id(c) -> str:
    return (await c.get("/api/v1/jobs", params={"page_size": 1})).json()["items"][0]["id"]


async def test_save_list_and_delete(api: Api, demo_index) -> None:
    c = api.client_for(email())
    jid = await first_job_id(c)
    r = await c.post(f"/api/v1/jobs/{jid}/save")
    assert r.status_code == 201 and r.json()["status"] == "saved"
    items = (await c.get("/api/v1/saved-jobs")).json()["items"]
    assert [i["job"]["id"] for i in items] == [jid]
    assert "overall_score" in items[0]["match"]
    assert (await c.delete(f"/api/v1/saved-jobs/{jid}")).status_code == 204
    assert (await c.get("/api/v1/saved-jobs")).json()["items"] == []


async def test_save_is_idempotent(api: Api, demo_index) -> None:
    c = api.client_for(email())
    jid = await first_job_id(c)
    assert (await c.post(f"/api/v1/jobs/{jid}/save")).status_code == 201
    again = await c.post(f"/api/v1/jobs/{jid}/save")
    assert again.status_code == 200
    assert len((await c.get("/api/v1/saved-jobs")).json()["items"]) == 1


async def test_save_unknown_job_404(api: Api, demo_index) -> None:
    r = await api.client_for(email()).post(f"/api/v1/jobs/{uuid.uuid4()}/save")
    assert r.status_code == 404


async def test_saved_jobs_isolated_per_user(api: Api, demo_index) -> None:
    a, b = api.client_for(email()), api.client_for(email())
    jid = await first_job_id(a)
    await a.post(f"/api/v1/jobs/{jid}/save")
    assert (await b.get("/api/v1/saved-jobs")).json()["items"] == []
    assert (await b.delete(f"/api/v1/saved-jobs/{jid}")).status_code == 404


async def test_update_status(api: Api, demo_index) -> None:
    c = api.client_for(email())
    jid = await first_job_id(c)
    await c.post(f"/api/v1/jobs/{jid}/save")
    r = await c.patch(f"/api/v1/saved-jobs/{jid}", json={"status": "applied"})
    assert r.status_code == 200 and r.json()["status"] == "applied"
    assert (await c.patch(f"/api/v1/saved-jobs/{jid}", json={"status": "nonsense"})).status_code == 422
