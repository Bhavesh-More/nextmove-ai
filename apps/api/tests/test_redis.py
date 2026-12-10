import os

import redis.asyncio as redis


async def test_redis_roundtrip() -> None:
    client = redis.from_url(os.environ.get("REDIS_URL", "redis://localhost:6379/0"))
    try:
        assert await client.ping() is True
        await client.set("nextmove:test", "ok", ex=5)
        assert await client.get("nextmove:test") == b"ok"
    finally:
        await client.aclose()
