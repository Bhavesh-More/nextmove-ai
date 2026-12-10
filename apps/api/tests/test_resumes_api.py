import uuid
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from pathlib import Path

import httpx
import pytest
from httpx import ASGITransport

from app.core.config import Settings
from app.main import create_app
from tests.helpers.pdfs import SAMPLE_RESUME_LINES, blank_pdf, make_pdf

TEST_DB = "postgresql+asyncpg://nextmove:nextmove@localhost:5432/nextmove_test"


@dataclass
class FakeQueue:
    enqueued: list[str] = field(default_factory=list)

    def enqueue_resume_parse(self, resume_id: str) -> None:
        self.enqueued.append(resume_id)


@dataclass
class Api:
    app: object
    queue: FakeQueue
    client_for: Callable[[str | None], httpx.AsyncClient]


@pytest.fixture
async def api(migrated_db: str, tmp_path: Path) -> AsyncIterator[Api]:
    queue = FakeQueue()
    settings = Settings(database_url=TEST_DB, app_env="test", storage_dir=str(tmp_path), max_resume_size_mb=1)
    app = create_app(settings, resume_queue=queue)
    clients: list[httpx.AsyncClient] = []

    def client_for(email: str | None) -> httpx.AsyncClient:
        headers = {"X-Demo-User": email} if email else {}
        c = httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test", headers=headers)
        clients.append(c)
        return c

    async with app.router.lifespan_context(app):
        yield Api(app, queue, client_for)
    for c in clients:
        await c.aclose()


def email() -> str:
    return f"{uuid.uuid4().hex[:8]}@example.com"


def pdf_files(content: bytes, name: str = "cv.pdf", ctype: str = "application/pdf"):
    return {"file": (name, content, ctype)}


async def process(api: Api, resume_id: str) -> None:
    await api.app.state.resume_processor.process(uuid.UUID(resume_id))


async def test_requires_user_identity(api: Api) -> None:
    r = await api.client_for(None).get("/api/v1/resumes")
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "unauthorized"


def test_demo_auth_refused_outside_development() -> None:
    with pytest.raises(ValueError, match="demo"):
        create_app(Settings(database_url=TEST_DB, app_env="production", demo_auth_enabled=True))


async def test_upload_valid_pdf_enqueues_job(api: Api) -> None:
    c = api.client_for(email())
    r = await c.post("/api/v1/resumes", files=pdf_files(make_pdf(SAMPLE_RESUME_LINES)))
    assert r.status_code == 202
    body = r.json()
    assert body["status"] == "pending"
    assert api.queue.enqueued == [body["id"]]


@pytest.mark.parametrize(
    ("content", "name", "ctype", "status"),
    [
        (b"hello", "cv.txt", "text/plain", 415),
        (b"not a pdf", "cv.pdf", "application/pdf", 415),  # bad magic bytes
        (b"", "cv.pdf", "application/pdf", 422),
        (b"%PDF-1.4" + b"0" * (2 * 1024 * 1024), "big.pdf", "application/pdf", 413),
    ],
)
async def test_upload_rejections(api: Api, content, name, ctype, status) -> None:
    r = await api.client_for(email()).post("/api/v1/resumes", files=pdf_files(content, name, ctype))
    assert r.status_code == status
    assert api.queue.enqueued == []


async def test_processing_populates_profile(api: Api) -> None:
    c = api.client_for(email())
    rid = (await c.post("/api/v1/resumes", files=pdf_files(make_pdf(SAMPLE_RESUME_LINES)))).json()["id"]
    await process(api, rid)

    resume = (await c.get(f"/api/v1/resumes/{rid}")).json()
    assert resume["status"] == "parsed"
    assert resume["fact_count"] > 0

    profile = (await c.get("/api/v1/profile")).json()
    assert {"Python", "Docker"} <= {s["name"] for s in profile["skills"]}
    assert profile["experience"][0]["company"] == "Acme Labs"
    assert profile["education"][0]["institution"] == "Pune University"
    assert profile["certifications"] == ["AWS Cloud Practitioner"]


async def test_malformed_pdf_marks_resume_failed(api: Api) -> None:
    c = api.client_for(email())
    rid = (await c.post("/api/v1/resumes", files=pdf_files(b"%PDF-1.4 garbage garbage"))).json()["id"]
    await process(api, rid)
    resume = (await c.get(f"/api/v1/resumes/{rid}")).json()
    assert resume["status"] == "failed"
    assert resume["error"]
    assert (await c.get("/api/v1/profile")).json()["skills"] == []


async def test_blank_pdf_marks_resume_failed(api: Api) -> None:
    c = api.client_for(email())
    rid = (await c.post("/api/v1/resumes", files=pdf_files(blank_pdf()))).json()["id"]
    await process(api, rid)
    resume = (await c.get(f"/api/v1/resumes/{rid}")).json()
    assert resume["status"] == "failed"
    assert "no extractable text" in resume["error"].lower()


async def test_resumes_are_isolated_between_users(api: Api) -> None:
    a, b = api.client_for(email()), api.client_for(email())
    rid = (await a.post("/api/v1/resumes", files=pdf_files(make_pdf(SAMPLE_RESUME_LINES)))).json()["id"]
    assert (await b.get(f"/api/v1/resumes/{rid}")).status_code == 404
    assert (await b.get("/api/v1/resumes")).json()["items"] == []
    assert len((await a.get("/api/v1/resumes")).json()["items"]) == 1


async def test_unknown_resume_404(api: Api) -> None:
    r = await api.client_for(email()).get(f"/api/v1/resumes/{uuid.uuid4()}")
    assert r.status_code == 404


async def test_profile_defaults_empty(api: Api) -> None:
    p = (await api.client_for(email()).get("/api/v1/profile")).json()
    assert p["skills"] == [] and p["experience"] == [] and p["career_interests"] == []


async def test_profile_update_persists_and_dedupes_skills(api: Api) -> None:
    c = api.client_for(email())
    payload = {
        "headline": "Aspiring backend engineer",
        "location": "Pune",
        "experience_level": "entry",
        "career_interests": ["backend", "ml"],
        "skills": [{"name": "Python"}, {"name": "python"}, {"name": "Go"}],
        "experience": [{"company": "X", "title": "Intern", "description": "did things"}],
        "education": [{"institution": "PU", "degree": "BTech"}],
        "certifications": [],
        "projects": [],
    }
    r = await c.put("/api/v1/profile", json=payload)
    assert r.status_code == 200
    got = (await c.get("/api/v1/profile")).json()
    assert got["headline"] == "Aspiring backend engineer"
    assert sorted(s["name"].lower() for s in got["skills"]) == ["go", "python"]
    assert got["experience"][0]["company"] == "X"
    # replace semantics
    payload["skills"] = [{"name": "Rust"}]
    await c.put("/api/v1/profile", json=payload)
    assert [s["name"] for s in (await c.get("/api/v1/profile")).json()["skills"]] == ["Rust"]


async def test_profile_validation_rejects_bad_experience_level(api: Api) -> None:
    r = await api.client_for(email()).put(
        "/api/v1/profile",
        json={"experience_level": "godlike", "skills": [], "experience": [], "education": []},
    )
    assert r.status_code == 422


async def test_reprocessing_does_not_duplicate_skills(api: Api) -> None:
    c = api.client_for(email())
    pdf = make_pdf(SAMPLE_RESUME_LINES)
    for _ in range(2):
        rid = (await c.post("/api/v1/resumes", files=pdf_files(pdf))).json()["id"]
        await process(api, rid)
    names = [s["name"].lower() for s in (await c.get("/api/v1/profile")).json()["skills"]]
    assert len(names) == len(set(names))


async def test_celery_task_processes_resume_end_to_end(api: Api, tmp_path: Path, monkeypatch) -> None:
    import asyncio

    from app.workers import celery_app as worker

    monkeypatch.setattr(worker.settings, "storage_dir", str(tmp_path))
    c = api.client_for(email())
    rid = (await c.post("/api/v1/resumes", files=pdf_files(make_pdf(SAMPLE_RESUME_LINES)))).json()["id"]
    result = await asyncio.to_thread(worker.parse_resume.apply, args=[rid])
    assert result.successful()
    assert (await c.get(f"/api/v1/resumes/{rid}")).json()["status"] == "parsed"
