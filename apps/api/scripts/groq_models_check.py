"""Non-billable check: does the configured GROQ_MODEL exist for this key? Prints no secrets."""

import asyncio

import httpx

from app.core.config import get_settings


async def main() -> int:
    s = get_settings()
    if not s.groq_api_key:
        print("GROQ_API_KEY not set")
        return 2
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.get(f"{s.groq_base_url.rstrip('/')}/models", headers={"Authorization": f"Bearer {s.groq_api_key}"})
    print("status", r.status_code)
    if r.status_code != 200:
        return 1
    ids = sorted(m["id"] for m in r.json().get("data", []))
    print("models available:", len(ids))
    print("configured model", s.groq_model, "->", "AVAILABLE" if s.groq_model in ids else "NOT FOUND")
    return 0 if s.groq_model in ids else 1


raise SystemExit(asyncio.run(main()))
