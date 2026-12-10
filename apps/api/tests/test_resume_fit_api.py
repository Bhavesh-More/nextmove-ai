from tests.test_tailoring_api import T, parsed_resume, t, target_job  # noqa: F401


async def test_fit_requires_a_resume_then_reports_evidence(t: T) -> None:  # noqa: F811
    job = await target_job(t)
    async with t.client("fit-a@example.com") as c:
        none = await c.get(f"/api/v1/jobs/{job}/resume-fit")
        assert none.status_code == 404 and none.json()["error"]["code"] == "not_found"

        rid = await parsed_resume(t, c)
        r = await c.get(f"/api/v1/jobs/{job}/resume-fit")
        assert r.status_code == 200
        body = r.json()
        assert body["resume_id"] == rid and 0 <= body["fit_score"] <= 100
        assert body["outlook"]["band"] in {"strong", "good", "fair", "low"} and body["outlook"]["caveat"]
        sk = {x["skill"]: x for x in body["requirements"]}
        assert sk["kubernetes"]["status"] == "missing" and sk["kubernetes"]["posting_evidence"]
        assert sk["python"]["status"] != "missing" and sk["python"]["resume_evidence"]
        assert any(rec["priority"] == "high" for rec in body["recommendations"])


async def test_fit_is_scoped_to_the_signed_in_user(t: T) -> None:  # noqa: F811
    job = await target_job(t)
    async with t.client("fit-owner@example.com") as owner:
        rid = await parsed_resume(t, owner)
    async with t.client("fit-other@example.com") as other:
        r = await other.get(f"/api/v1/jobs/{job}/resume-fit", params={"resume_id": rid})
        assert r.status_code == 404
        assert (await other.get(f"/api/v1/jobs/{job}/resume-fit")).status_code == 404
