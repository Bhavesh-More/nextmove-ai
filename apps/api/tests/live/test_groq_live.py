"""OPT-IN live checks against the real Groq API (consumes a tiny amount of credit).

Run explicitly:  RUN_LIVE_GROQ=1 uv run pytest -m live tests/live -s
Never part of the default suite.
"""

import os

import pytest

from app.core.config import Settings
from app.llm.groq import GroqClient

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(os.environ.get("RUN_LIVE_GROQ") != "1", reason="set RUN_LIVE_GROQ=1 to run live Groq checks"),
]


def live_client() -> GroqClient:
    s = Settings()
    from dotenv import dotenv_values

    from app.core.config import REPO_ROOT

    env = dotenv_values(REPO_ROOT / ".env")
    from app.llm.keys import collect_keys

    keys = collect_keys(env.get("GROQ_API_KEY") or "", env.get("GROQ_API_KEYS") or "")
    return GroqClient(api_keys=keys, base_url=s.groq_base_url, model=s.groq_model)


async def test_live_chat_roundtrip() -> None:
    res = await live_client().chat(
        [{"role": "user", "content": "Reply with the single word: pong"}], max_completion_tokens=200
    )
    assert res.content and res.usage.total_tokens > 0


async def test_live_tool_call() -> None:
    tool = {"type": "function", "function": {"name": "get_weather", "description": "Get weather for a city",
            "parameters": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}}}  # fmt: skip
    res = await live_client().chat(
        [{"role": "user", "content": "What's the weather in Pune? Use the tool."}],
        tools=[tool], tool_choice="auto", max_completion_tokens=300,
    )  # fmt: skip
    assert res.tool_calls and res.tool_calls[0].name == "get_weather"
