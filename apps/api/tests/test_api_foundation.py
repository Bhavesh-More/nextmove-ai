import httpx
import pytest
from fastapi import APIRouter
from httpx import ASGITransport

from app.core.config import Settings
from app.main import create_app

TEST_DB = "postgresql+asyncpg://nextmove:nextmove@localhost:5432/nextmove_test"


def make_client(app) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


@pytest.fixture
async def client(migrated_db):
    app = create_app(Settings(database_url=TEST_DB, app_env="test"))
    async with app.router.lifespan_context(app):
        async with make_client(app) as c:
            yield c


async def test_liveness(client):
    r = await client.get("/health/live")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


async def test_readiness_ok_when_db_and_redis_up(client):
    r = await client.get("/health/ready")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["checks"] == {"database": "ok", "redis": "ok"}


async def test_readiness_503_when_database_down(migrated_db):
    app = create_app(Settings(database_url="postgresql+asyncpg://nextmove:nextmove@localhost:1/nope", app_env="test"))
    async with app.router.lifespan_context(app):
        async with make_client(app) as c:
            r = await c.get("/health/ready")
            live = await c.get("/health/live")
    assert r.status_code == 503
    assert r.json()["checks"]["database"] == "error"
    assert r.json()["checks"]["redis"] == "ok"
    assert live.status_code == 200  # liveness independent of dependencies


async def test_readiness_503_when_redis_down(migrated_db):
    app = create_app(Settings(database_url=TEST_DB, redis_url="redis://localhost:1/0", app_env="test"))
    async with app.router.lifespan_context(app):
        async with make_client(app) as c:
            r = await c.get("/health/ready")
    assert r.status_code == 503
    assert r.json()["checks"] == {"database": "ok", "redis": "error"}


async def test_request_id_generated_and_echoed(client):
    r = await client.get("/health/live")
    assert len(r.headers["x-request-id"]) >= 16
    r2 = await client.get("/health/live", headers={"X-Request-ID": "abc-123"})
    assert r2.headers["x-request-id"] == "abc-123"


async def test_not_found_uses_error_envelope(client):
    r = await client.get("/api/v1/nope", headers={"X-Request-ID": "rid-1"})
    assert r.status_code == 404
    err = r.json()["error"]
    assert err["code"] == "not_found"
    assert err["request_id"] == "rid-1"
    assert isinstance(err["message"], str)


async def test_validation_error_envelope(migrated_db):
    router = APIRouter()

    @router.get("/api/v1/_echo")
    async def echo(n: int) -> dict[str, int]:
        return {"n": n}

    app = create_app(Settings(database_url=TEST_DB, app_env="test"), extra_routers=[router])
    async with app.router.lifespan_context(app):
        async with make_client(app) as c:
            r = await c.get("/api/v1/_echo", params={"n": "x"})
    assert r.status_code == 422
    err = r.json()["error"]
    assert err["code"] == "validation_error"
    assert err["details"][0]["loc"][-1] == "n"


async def test_unhandled_exception_hides_internals(migrated_db):
    router = APIRouter()

    @router.get("/api/v1/_boom")
    async def boom() -> None:
        raise RuntimeError("secret-internal-detail")

    app = create_app(Settings(database_url=TEST_DB, app_env="test"), extra_routers=[router])
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=ASGITransport(app=app, raise_app_exceptions=False), base_url="http://test"
        ) as c:
            r = await c.get("/api/v1/_boom")
    assert r.status_code == 500
    assert "secret-internal-detail" not in r.text
    assert "Traceback" not in r.text
    assert r.json()["error"]["code"] == "internal_error"


async def test_cors_allows_configured_origin_only(client):
    ok = await client.options(
        "/health/live",
        headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"},
    )
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:3000"
    bad = await client.options(
        "/health/live",
        headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in bad.headers


async def test_openapi_served(client):
    r = await client.get("/openapi.json")
    assert r.status_code == 200
    assert "/health/live" in r.json()["paths"]


async def test_llm_health_reports_key_pool_counts_without_secrets(migrated_db) -> None:
    secret = "gsk_SHOULD_NEVER_APPEAR_1"
    app = create_app(
        Settings(database_url=TEST_DB, app_env="test", groq_api_key=secret, groq_api_keys="gsk_two_x,gsk_three_y")
    )
    async with app.router.lifespan_context(app):
        async with make_client(app) as c:
            r = await c.get("/health/llm")
    body = r.json()
    assert r.status_code == 200
    assert body["configured_keys"] == 3 and body["active_keys"] == 3 and body["cooling_down_keys"] == 0
    assert secret not in r.text and "gsk_two_x" not in r.text
