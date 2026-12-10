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
