import uuid
from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import pytest_asyncio
from httpx import ASGITransport

from app.core.config import Settings
from app.llm.errors import LLMAuthError, LLMRateLimitError
from app.main import create_app
from tests.conftest import TEST_DB
from tests.helpers.llm import ScriptedLLM, call, text
from tests.test_resumes_api import email


class AgentApi:
    def __init__(self, app, llm) -> None:
        self.app, self.llm = app, llm

    def client(self, mail: str | None) -> httpx.AsyncClient:
        headers = {"X-Demo-User": mail} if mail else {}
        return httpx.AsyncClient(transport=ASGITransport(app=self.app), base_url="http://test", headers=headers)


@pytest_asyncio.fixture
async def aapi(migrated_db, tmp_path: Path, embedder, demo_index) -> AsyncIterator[AgentApi]:
    llm = ScriptedLLM(text("Hello from the agent"))
    app = create_app(
        Settings(database_url=TEST_DB, app_env="test", storage_dir=str(tmp_path)), embedder=embedder, llm=llm
    )
    async with app.router.lifespan_context(app):
        yield AgentApi(app, llm)


async def test_requires_identity(aapi) -> None:
    async with aapi.client(None) as c:
        assert (await c.get("/api/v1/agent/threads")).status_code == 401


async def test_thread_lifecycle_and_message_roundtrip(aapi) -> None:
    async with aapi.client(email()) as c:
        t = await c.post("/api/v1/agent/threads", json={})
        assert t.status_code == 201
        tid = t.json()["id"]
        r = await c.post(f"/api/v1/agent/threads/{tid}/messages", json={"content": "hello there"})
        assert r.status_code == 200
        body = r.json()
        assert body["reply"] == "Hello from the agent" and body["tool_calls"] == [] and body["steps"] == 1
        assert body["usage"]["total_tokens"] == 15
        detail = (await c.get(f"/api/v1/agent/threads/{tid}")).json()
        assert [m["role"] for m in detail["messages"]] == ["user", "assistant"]
        assert detail["title"] == "hello there"
        listing = (await c.get("/api/v1/agent/threads")).json()["items"]
        assert [x["id"] for x in listing] == [tid]


async def test_tool_trace_is_returned(aapi) -> None:
    aapi.llm.steps = [call("search_jobs", {"query": "data analyst", "limit": 2}), text("Here are some roles.")]
    async with aapi.client(email()) as c:
        tid = (await c.post("/api/v1/agent/threads", json={})).json()["id"]
        body = (await c.post(f"/api/v1/agent/threads/{tid}/messages", json={"content": "find data jobs"})).json()
        assert body["tool_calls"][0]["tool"] == "search_jobs" and body["tool_calls"][0]["ok"] is True
        detail = (await c.get(f"/api/v1/agent/threads/{tid}")).json()
        assert detail["messages"][-1]["tool_calls"][0]["tool"] == "search_jobs"


async def test_threads_are_private(aapi) -> None:
    async with aapi.client(email()) as a, aapi.client(email()) as b:
        tid = (await a.post("/api/v1/agent/threads", json={})).json()["id"]
        assert (await b.get(f"/api/v1/agent/threads/{tid}")).status_code == 404
        assert (await b.post(f"/api/v1/agent/threads/{tid}/messages", json={"content": "hi"})).status_code == 404
        assert (await b.get("/api/v1/agent/threads")).json()["items"] == []
        assert (await b.get(f"/api/v1/agent/threads/{uuid.uuid4()}")).status_code == 404


async def test_message_validation(aapi) -> None:
    async with aapi.client(email()) as c:
        tid = (await c.post("/api/v1/agent/threads", json={})).json()["id"]
        assert (await c.post(f"/api/v1/agent/threads/{tid}/messages", json={"content": ""})).status_code == 422
        assert (await c.post(f"/api/v1/agent/threads/{tid}/messages", json={"content": "x" * 4001})).status_code == 422
        assert (await c.post(f"/api/v1/agent/threads/{tid}/messages", json={})).status_code == 422


async def test_llm_errors_map_to_clean_http_errors(aapi) -> None:
    async with aapi.client(email()) as c:
        tid = (await c.post("/api/v1/agent/threads", json={})).json()["id"]
        aapi.llm.steps = [LLMRateLimitError("limit", 7.0)]
        r = await c.post(f"/api/v1/agent/threads/{tid}/messages", json={"content": "hi"})
        assert r.status_code == 429 and r.json()["error"]["code"] == "llm_rate_limited"
        assert r.headers["retry-after"] == "7"
        aapi.llm.steps = [LLMAuthError("bad key gsk_SECRET")]
        r = await c.post(f"/api/v1/agent/threads/{tid}/messages", json={"content": "hi"})
        assert r.status_code == 502 and r.json()["error"]["code"] == "llm_unavailable"
        assert "gsk_SECRET" not in r.text


async def test_agent_reports_not_configured_without_api_key(migrated_db, tmp_path, embedder) -> None:
    app = create_app(
        Settings(database_url=TEST_DB, app_env="test", storage_dir=str(tmp_path), groq_api_key=""), embedder=embedder
    )
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test", headers={"X-Demo-User": email()}
        ) as c:
            tid = (await c.post("/api/v1/agent/threads", json={})).json()["id"]
            r = await c.post(f"/api/v1/agent/threads/{tid}/messages", json={"content": "hi"})
    assert r.status_code == 503 and r.json()["error"]["code"] == "llm_not_configured"
