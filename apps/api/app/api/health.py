import asyncio

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

router = APIRouter(prefix="/health", tags=["health"])

CHECK_TIMEOUT_S = 2.0


@router.get("/live")
async def live() -> dict[str, str]:
    return {"status": "ok"}


async def _check_db(request: Request) -> str:
    try:
        async with asyncio.timeout(CHECK_TIMEOUT_S):
            async with request.app.state.engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
        return "ok"
    except Exception:
        return "error"


async def _check_redis(request: Request) -> str:
    try:
        async with asyncio.timeout(CHECK_TIMEOUT_S):
            await request.app.state.redis.ping()
        return "ok"
    except Exception:
        return "error"


@router.get("/ready")
async def ready(request: Request) -> JSONResponse:
    db, redis_status = await asyncio.gather(_check_db(request), _check_redis(request))
    checks = {"database": db, "redis": redis_status}
    healthy = all(v == "ok" for v in checks.values())
    return JSONResponse(
        status_code=200 if healthy else 503,
        content={"status": "ok" if healthy else "unavailable", "checks": checks},
    )


@router.get("/llm")
async def llm_keys(request: Request) -> dict[str, object]:
    """Key-pool summary for operators. Counts and timings only; never key material."""
    llm = request.app.state.llm
    status_fn = getattr(llm, "key_status", None)
    status = status_fn() if callable(status_fn) else []
    usable = [k for k in status if k["state"] == "active"]
    waits = [k["available_in_s"] for k in status if k["state"] == "cooldown"]
    return {
        "configured_keys": len(status),
        "active_keys": len(usable),
        "cooling_down_keys": len(waits),
        "rejected_keys": sum(1 for k in status if k["state"] == "rejected"),
        "next_key_available_in_s": None if usable or not waits else round(min(waits), 1),
    }
