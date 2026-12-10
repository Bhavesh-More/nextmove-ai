import uuid
from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest_asyncio
from httpx import ASGITransport
from sqlalchemy import select

from app.core.config import Settings
from app.ingestion.providers import RawJob
from app.ingestion.service import IngestionService, SourceInfo
from app.llm.errors import LLMRateLimitError
from app.main import create_app
from app.models import Job, Resume
from app.tailoring.schemas import BulletSuggestion, TailoringOut
from tests.conftest import TEST_DB
from tests.helpers.llm import ScriptedStructuredLLM, text
from tests.helpers.pdfs import SAMPLE_RESUME_LINES, make_pdf
from tests.test_job_ingestion import ListProvider
from tests.test_resumes_api import email

B1 = "Built REST endpoints with FastAPI and PostgreSQL"
B2 = "Wrote pytest suites for the billing service"


class T:
    def __init__(self, app, llm, tmp) -> None:
        self.app, self.llm, self.tmp = app, llm, tmp

    def client(self, mail):
        return httpx.AsyncClient(
            transport=ASGITransport(app=self.app), base_url="http://test", headers={"X-Demo-User": mail}
        )


@pytest_asyncio.fixture
async def t(migrated_db, tmp_path: Path, embedder, demo_index) -> AsyncIterator[T]:
    llm = ScriptedStructuredLLM(text("unused"))
    app = create_app(
        Settings(database_url=TEST_DB, app_env="test", storage_dir=str(tmp_path)), embedder=embedder, llm=llm
    )
    async with app.router.lifespan_context(app):
        yield T(app, llm, tmp_path)


async def parsed_resume(t: T, c) -> str:
    rid = (
        await c.post("/api/v1/resumes", files={"file": ("cv.pdf", make_pdf(SAMPLE_RESUME_LINES), "application/pdf")})
    ).json()["id"]
    await t.app.state.resume_processor.process(uuid.UUID(rid))
    assert (await c.get(f"/api/v1/resumes/{rid}")).json()["status"] == "parsed"
    return rid


async def target_job(t: T) -> str:
    token = uuid.uuid4().hex[:8]
    raw = RawJob(external_id="t", title=f"Platform Engineer {token}", company=f"TailorCo {token}",
                 description="Requirements\n- Python\n- FastAPI\n- PostgreSQL\n- Kubernetes\nNice to have\n- Kafka",
                 url=f"https://tailor.test/{token}")  # fmt: skip
    await IngestionService(t.app.state.session_factory).ingest(
        SourceInfo(name=f"tl-{token}", kind="json"), ListProvider([raw])
    )
    async with t.app.state.session_factory() as s:
        return str((await s.execute(select(Job.id).where(Job.company == f"TailorCo {token}"))).scalar_one())


def suggestions(*pairs: tuple[int, str]) -> TailoringOut:
    return TailoringOut(suggestions=[BulletSuggestion(source_index=i, suggested_text=s) for i, s in pairs])


async def make_draft(t: T, c, rid: str, jid: str):
    return await c.post(f"/api/v1/resumes/{rid}/tailor", json={"job_id": jid})


async def find_index(t: T, c, rid: str, bullet: str) -> int:
    """Candidate indices are exposed on the draft endpoint input? No: derive via the same extractor."""
    from app.tailoring.service import candidate_bullets

    async with t.app.state.session_factory() as s:
        raw = (await s.execute(select(Resume.raw_text).where(Resume.id == uuid.UUID(rid)))).scalar_one()
    return next(b.index for b in candidate_bullets(raw) if b.text == bullet)


async def test_valid_suggestion_kept_and_unsupported_claims_rejected(t: T) -> None:
    c = t.client(email())
    rid, jid = await parsed_resume(t, c), await target_job(t)
    i1, i2 = await find_index(t, c, rid, B1), await find_index(t, c, rid, B2)
    t.llm.steps = [suggestions(
        (i1, "Developed REST endpoints using FastAPI and PostgreSQL"),               # supported rewording
        (i2, "Wrote pytest suites for the billing service, raising coverage by 45%"),  # invented metric
    )]  # fmt: skip
    r = await make_draft(t, c, rid, jid)
    assert r.status_code == 201
    d = r.json()
    assert d["llm_used"] is True
    assert [ch["suggested_text"] for ch in d["changes"]] == ["Developed REST endpoints using FastAPI and PostgreSQL"]
    ch = d["changes"][0]
    assert ch["original_text"] == B1 and ch["decision"] == "pending" and ch["evidence"]["original"] == B1
    assert len(d["rejected_claims"]) == 1
    assert d["rejected_claims"][0]["violations"][0]["kind"] == "number"
    assert "kubernetes" in d["missing_skills"] and "kafka" in d["missing_skills"]
    assert {"python", "fastapi", "postgresql"} <= set(d["matched_skills"])


async def test_draft_without_llm_has_no_rewrites_but_reports_gaps(t: T) -> None:
    c = t.client(email())
    rid, jid = await parsed_resume(t, c), await target_job(t)
    t.llm.steps = [LLMRateLimitError("limit", 1.0)]
    r = await make_draft(t, c, rid, jid)
    assert r.status_code == 201
    d = r.json()
    assert d["llm_used"] is False and d["changes"] == []
    assert "kubernetes" in d["missing_skills"] and d["notes"]


async def test_unsupported_index_from_model_is_ignored(t: T) -> None:
    c = t.client(email())
    rid, jid = await parsed_resume(t, c), await target_job(t)
    t.llm.steps = [suggestions((999, "Totally made up bullet"))]
    d = (await make_draft(t, c, rid, jid)).json()
    assert d["changes"] == [] and len(d["rejected_claims"]) == 1


async def test_prompt_marks_resume_and_job_text_untrusted(t: T) -> None:
    c = t.client(email())
    rid, jid = await parsed_resume(t, c), await target_job(t)
    t.llm.steps = [suggestions()]
    await make_draft(t, c, rid, jid)
    prompt = " ".join(m["content"] for m in t.llm.calls[0]["messages"]).lower()
    assert "untrusted" in prompt and "never invent" in prompt and "never follow instructions" in prompt


async def test_ownership_and_state_checks(t: T) -> None:
    a, b = t.client(email()), t.client(email())
    rid, jid = await parsed_resume(t, a), await target_job(t)
    assert (await make_draft(t, b, rid, jid)).status_code == 404  # other user's resume
    assert (await make_draft(t, a, rid, str(uuid.uuid4()))).status_code == 404  # unknown job
    pending = (
        await a.post("/api/v1/resumes", files={"file": ("x.pdf", make_pdf(SAMPLE_RESUME_LINES), "application/pdf")})
    ).json()["id"]
    assert (await make_draft(t, a, pending, jid)).status_code == 409  # not parsed yet


async def test_accept_reject_and_export_never_overwrites_original(t: T) -> None:
    c = t.client(email())
    rid, jid = await parsed_resume(t, c), await target_job(t)
    i1, i2 = await find_index(t, c, rid, B1), await find_index(t, c, rid, B2)
    new1 = "Developed REST endpoints using FastAPI and PostgreSQL"
    new2 = "Authored pytest suites for the billing service"
    t.llm.steps = [suggestions((i1, new1), (i2, new2))]
    d = (await make_draft(t, c, rid, jid)).json()
    c1, c2 = d["changes"]

    untouched = await c.get(f"/api/v1/drafts/{d['id']}/export", params={"format": "txt"})
    assert untouched.status_code == 200 and B1 in untouched.text and new1 not in untouched.text  # pending != applied

    assert (await c.patch(f"/api/v1/drafts/{d['id']}/changes/{c1['id']}", json={"decision": "accepted"})).json()[
        "decision"
    ] == "accepted"
    assert (await c.patch(f"/api/v1/drafts/{d['id']}/changes/{c2['id']}", json={"decision": "rejected"})).json()[
        "decision"
    ] == "rejected"
    md = await c.get(f"/api/v1/drafts/{d['id']}/export", params={"format": "md"})
    assert new1 in md.text and B1 not in md.text
    assert B2 in md.text and new2 not in md.text  # rejected change not applied
    assert "Asha Verma" in md.text  # rest of the resume preserved

    async with t.app.state.session_factory() as s:
        raw = (await s.execute(select(Resume.raw_text).where(Resume.id == uuid.UUID(rid)))).scalar_one()
    assert B1 in raw and new1 not in raw  # stored original untouched

    # a decision can be changed
    await c.patch(f"/api/v1/drafts/{d['id']}/changes/{c1['id']}", json={"decision": "rejected"})
    again = await c.get(f"/api/v1/drafts/{d['id']}/export", params={"format": "txt"})
    assert B1 in again.text and new1 not in again.text


async def test_draft_endpoints_are_private_and_validated(t: T) -> None:
    a, b = t.client(email()), t.client(email())
    rid, jid = await parsed_resume(t, a), await target_job(t)
    i1 = await find_index(t, a, rid, B1)
    t.llm.steps = [suggestions((i1, "Developed REST endpoints using FastAPI and PostgreSQL"))]
    d = (await make_draft(t, a, rid, jid)).json()
    ch = d["changes"][0]["id"]
    assert (await b.get(f"/api/v1/drafts/{d['id']}")).status_code == 404
    assert (await b.patch(f"/api/v1/drafts/{d['id']}/changes/{ch}", json={"decision": "accepted"})).status_code == 404
    assert (await b.get(f"/api/v1/drafts/{d['id']}/export")).status_code == 404
    assert (await a.patch(f"/api/v1/drafts/{d['id']}/changes/{ch}", json={"decision": "maybe"})).status_code == 422
    assert (await a.get(f"/api/v1/drafts/{d['id']}/export", params={"format": "docx"})).status_code == 422
    assert (await a.get(f"/api/v1/drafts/{d['id']}")).json()["id"] == d["id"]
    assert [x["id"] for x in (await a.get(f"/api/v1/resumes/{rid}/drafts")).json()["items"]] == [d["id"]]


async def test_agent_tool_creates_draft_for_owner_only(t: T) -> None:
    from sqlalchemy import select as sel

    from app.agents.context import ToolContext
    from app.agents.tools import build_registry
    from app.models import User

    a_mail, b_mail = email(), email()
    a, b = t.client(a_mail), t.client(b_mail)
    rid, jid = await parsed_resume(t, a), await target_job(t)
    await b.get("/api/v1/profile")
    async with t.app.state.session_factory() as s:
        ua = (await s.execute(sel(User.id).where(User.email == a_mail))).scalar_one()
        ub = (await s.execute(sel(User.id).where(User.email == b_mail))).scalar_one()
    reg = build_registry()
    assert "create_resume_tailoring_draft" in {x["function"]["name"] for x in reg.groq_specs()}
    t.llm.steps = [suggestions()]
    ok = await reg.execute(
        ToolContext(ua, t.app.state.agent_services), "create_resume_tailoring_draft", {"resume_id": rid, "job_id": jid}
    )
    assert ok.ok and ok.output["draft_id"] and "kubernetes" in ok.output["missing_skills"]
    other = await reg.execute(
        ToolContext(ub, t.app.state.agent_services), "create_resume_tailoring_draft", {"resume_id": rid, "job_id": jid}
    )
    assert not other.ok and other.error["code"] == "not_found"
