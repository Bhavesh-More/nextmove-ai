import uuid
from dataclasses import dataclass, field

import httpx
import pytest_asyncio
from httpx import ASGITransport

from app.core.config import Settings
from app.main import create_app
from tests.conftest import TEST_DB
from tests.test_resumes_api import email


@dataclass
class FakeEvalQueue:
    enqueued: list[str] = field(default_factory=list)

    def enqueue_evaluation(self, run_id: str) -> None:
        self.enqueued.append(run_id)


@pytest_asyncio.fixture
async def ev(migrated_db, tmp_path, embedder, demo_index):
    q = FakeEvalQueue()
    app = create_app(
        Settings(database_url=TEST_DB, app_env="test", storage_dir=str(tmp_path)), embedder=embedder, eval_queue=q
    )
    async with app.router.lifespan_context(app):
        yield app, q


def client(app, mail):
    return httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test", headers={"X-Demo-User": mail})


async def test_run_is_queued_executed_and_retrievable(ev) -> None:
    app, q = ev
    async with client(app, email()) as c:
        r = await c.post("/api/v1/evaluations/run", json={"methods": ["keyword", "hybrid"], "ks": [5]})
        assert r.status_code == 202 and r.json()["status"] == "queued"
        rid = r.json()["id"]
        assert q.enqueued == [rid]

        await app.state.evaluation_service.execute(uuid.UUID(rid))

        detail = (await c.get(f"/api/v1/evaluations/{rid}")).json()
        assert detail["status"] == "completed" and detail["finished_at"]
        rep = detail["report"]
        assert set(rep["retrieval"]) == {"keyword", "hybrid"}
        assert 0 <= rep["retrieval"]["hybrid"]["ndcg@5"] <= 1
        assert rep["dataset"]["human_reviewed_pairs"] == 0
        assert rep["agent"]["status"] == "skipped"
        rows = {(x["category"], x["method"], x["metric"]) for x in detail["results"]}
        assert ("retrieval", "hybrid", "ndcg@5") in rows and ("explanation", None, "evidence_coverage") in rows
        assert ("fairness", None, "max_score_delta") in rows

        listing = (await c.get("/api/v1/evaluations")).json()["items"]
        assert [i["id"] for i in listing] == [rid]
        assert listing[0]["summary"]["hybrid"]["ndcg@5"] == rep["retrieval"]["hybrid"]["ndcg@5"]


async def test_runs_are_private_and_validated(ev) -> None:
    app, _ = ev
    async with client(app, email()) as a, client(app, email()) as b:
        rid = (await a.post("/api/v1/evaluations/run", json={})).json()["id"]
        assert (await b.get(f"/api/v1/evaluations/{rid}")).status_code == 404
        assert (await b.get("/api/v1/evaluations")).json()["items"] == []
        assert (await a.post("/api/v1/evaluations/run", json={"methods": ["telepathy"]})).status_code == 422
        assert (await a.post("/api/v1/evaluations/run", json={"ks": [0]})).status_code == 422
        assert (await a.get(f"/api/v1/evaluations/{uuid.uuid4()}")).status_code == 404


async def test_failed_run_is_recorded_without_traceback(ev, monkeypatch) -> None:
    app, _ = ev
    async with client(app, email()) as c:
        rid = (await c.post("/api/v1/evaluations/run", json={"methods": ["hybrid"]})).json()["id"]

        async def boom(*a, **k):
            raise RuntimeError("secret internals /etc/passwd")

        monkeypatch.setattr(app.state.evaluation_service._runner, "run", boom)
        await app.state.evaluation_service.execute(uuid.UUID(rid))
        d = (await c.get(f"/api/v1/evaluations/{rid}")).json()
    assert d["status"] == "failed"
    assert d["error"] == "Evaluation failed (RuntimeError)"
    assert "passwd" not in str(d) and "Traceback" not in str(d)
    assert d["results"] == []


async def test_execute_is_idempotent_for_finished_runs(ev) -> None:
    app, _ = ev
    async with client(app, email()) as c:
        rid = (await c.post("/api/v1/evaluations/run", json={"methods": ["keyword"], "ks": [5]})).json()["id"]
        svc = app.state.evaluation_service
        await svc.execute(uuid.UUID(rid))
        first = (await c.get(f"/api/v1/evaluations/{rid}")).json()
        await svc.execute(uuid.UUID(rid))  # e.g. duplicate queue delivery
        second = (await c.get(f"/api/v1/evaluations/{rid}")).json()
    assert first["finished_at"] == second["finished_at"] and len(first["results"]) == len(second["results"])


async def test_requires_identity(ev) -> None:
    app, _ = ev
    async with httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        assert (await c.get("/api/v1/evaluations")).status_code == 401
