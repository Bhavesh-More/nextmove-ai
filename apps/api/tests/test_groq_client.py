import json
import logging

import httpx
import pytest
from pydantic import BaseModel

from app.llm.errors import (
    LLMAuthError,
    LLMBadRequestError,
    LLMConfigError,
    LLMModelUnavailableError,
    LLMRateLimitError,
    LLMResponseError,
    LLMServerError,
    LLMTimeoutError,
    LLMToolCallError,
)
from app.llm.groq import GroqClient, to_strict_schema
from app.llm.pricing import estimate_cost_usd

KEY = "gsk_TEST_SECRET_KEY_123"
BASE = "https://api.groq.com/openai/v1"


def ok_body(content: str | None = "hello", tool_calls=None, usage=None) -> dict:
    msg: dict = {"role": "assistant", "content": content}
    if tool_calls:
        msg["tool_calls"] = tool_calls
    return {
        "id": "x", "model": "openai/gpt-oss-120b",
        "choices": [{"index": 0, "message": msg, "finish_reason": "tool_calls" if tool_calls else "stop"}],
        "usage": usage or {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
    }  # fmt: skip


class Recorder:
    def __init__(self, *responses: httpx.Response | Exception) -> None:
        self.responses = list(responses)
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        r = self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]
        if isinstance(r, Exception):
            raise r
        return r


def client(rec: Recorder, **kw) -> tuple[GroqClient, list[float]]:
    sleeps: list[float] = []
    now = [1000.0]

    async def fake_sleep(s: float) -> None:
        sleeps.append(s)
        now[0] += s  # cooldowns are clock-based, so sleeping must move the clock

    c = GroqClient(
        api_key=kw.pop("api_key", KEY), base_url=kw.pop("base_url", BASE),
        model=kw.pop("model", "openai/gpt-oss-120b"), transport=httpx.MockTransport(rec),
        sleep=fake_sleep, clock=lambda: now[0], **kw,
    )  # fmt: skip
    return c, sleeps


def j(status: int, body: dict | None = None, headers: dict | None = None) -> httpx.Response:
    return httpx.Response(status, json=body or {}, headers=headers)


MSGS = [{"role": "user", "content": "hi"}]


async def test_successful_generation_and_request_shape() -> None:
    rec = Recorder(j(200, ok_body("hi there")))
    c, _ = client(rec)
    res = await c.chat(MSGS)
    assert res.content == "hi there"
    assert (res.usage.prompt_tokens, res.usage.completion_tokens, res.usage.total_tokens) == (10, 5, 15)
    req = rec.requests[0]
    assert str(req.url) == f"{BASE}/chat/completions"
    assert req.headers["authorization"] == f"Bearer {KEY}"
    body = json.loads(req.content)
    assert body["model"] == "openai/gpt-oss-120b" and body["messages"] == MSGS
    for unsupported in ("logprobs", "logit_bias", "top_logprobs", "n", "stream", "parallel_tool_calls"):
        assert unsupported not in body


async def test_model_and_base_url_are_configurable() -> None:
    rec = Recorder(j(200, ok_body()))
    c, _ = client(rec, model="openai/gpt-oss-20b", base_url="https://example.test/v1/")
    await c.chat(MSGS)
    assert str(rec.requests[0].url) == "https://example.test/v1/chat/completions"
    assert json.loads(rec.requests[0].content)["model"] == "openai/gpt-oss-20b"


TOOL = {"type": "function", "function": {"name": "search_jobs", "description": "d",
                                         "parameters": {"type": "object", "properties": {"q": {"type": "string"}}}}}  # fmt: skip


async def test_tool_call_response_is_parsed() -> None:
    calls = [{"id": "call_1", "type": "function", "function": {"name": "search_jobs", "arguments": '{"q": "python"}'}}]
    rec = Recorder(j(200, ok_body(None, calls)))
    c, _ = client(rec)
    res = await c.chat(MSGS, tools=[TOOL], tool_choice="auto")
    assert res.content is None and res.finish_reason == "tool_calls"
    (tc,) = res.tool_calls
    assert (tc.id, tc.name, tc.arguments) == ("call_1", "search_jobs", {"q": "python"})
    assert tc.arguments_error is None
    body = json.loads(rec.requests[0].content)
    assert body["tools"] == [TOOL] and body["tool_choice"] == "auto"


async def test_malformed_tool_arguments_are_flagged_not_crashing() -> None:
    calls = [{"id": "c", "type": "function", "function": {"name": "search_jobs", "arguments": "{not json"}}]
    c, _ = client(Recorder(j(200, ok_body(None, calls))))
    (tc,) = (await c.chat(MSGS, tools=[TOOL])).tool_calls
    assert tc.arguments is None and tc.arguments_error


async def test_non_object_tool_arguments_flagged() -> None:
    calls = [{"id": "c", "type": "function", "function": {"name": "t", "arguments": "[1,2]"}}]
    c, _ = client(Recorder(j(200, ok_body(None, calls))))
    (tc,) = (await c.chat(MSGS, tools=[TOOL])).tool_calls
    assert tc.arguments is None and "object" in (tc.arguments_error or "")


async def test_malformed_envelope_raises_response_error() -> None:
    c, _ = client(Recorder(j(200, {"unexpected": True})))
    with pytest.raises(LLMResponseError):
        await c.chat(MSGS)


async def test_non_json_body_raises_response_error() -> None:
    c, _ = client(Recorder(httpx.Response(200, text="<html>oops</html>")))
    with pytest.raises(LLMResponseError):
        await c.chat(MSGS)


class Answer(BaseModel):
    verdict: str
    score: int
    notes: list[str] = []
    extra: str | None = None


async def test_structured_output_valid() -> None:
    content = json.dumps({"verdict": "good", "score": 4, "notes": ["a"], "extra": None})
    rec = Recorder(j(200, ok_body(content)))
    c, _ = client(rec)
    res = await c.structured(MSGS, Answer)
    assert res.parsed == Answer(verdict="good", score=4, notes=["a"], extra=None)
    rf = json.loads(rec.requests[0].content)["response_format"]
    assert rf["type"] == "json_schema" and rf["json_schema"]["strict"] is True
    schema = rf["json_schema"]["schema"]
    assert schema["additionalProperties"] is False
    assert set(schema["required"]) == {"verdict", "score", "notes", "extra"}


async def test_structured_output_not_strict_for_unlisted_models() -> None:
    rec = Recorder(j(200, ok_body(json.dumps({"verdict": "v", "score": 1, "notes": [], "extra": None}))))
    c, _ = client(rec, model="some/other-model")
    await c.structured(MSGS, Answer)
    assert json.loads(rec.requests[0].content)["response_format"]["json_schema"]["strict"] is False


@pytest.mark.parametrize(
    "content", ["not json at all", json.dumps({"verdict": "x"}), json.dumps({"verdict": 1, "score": "a"}), None]
)
async def test_structured_output_invalid_raises(content) -> None:
    c, _ = client(Recorder(j(200, ok_body(content))))
    with pytest.raises(LLMResponseError):
        await c.structured(MSGS, Answer)


async def test_structured_rejects_tools_combination() -> None:
    c, _ = client(Recorder(j(200, ok_body())))
    with pytest.raises(ValueError, match="tools"):
        await c.structured(MSGS, Answer, tools=[TOOL])


def test_strict_schema_inlines_refs_and_closes_objects() -> None:
    class Inner(BaseModel):
        a: int

    class Outer(BaseModel):
        inner: Inner
        items: list[Inner]

    s = to_strict_schema(Outer)
    assert "$defs" not in s and "$ref" not in json.dumps(s)
    assert s["properties"]["inner"]["additionalProperties"] is False
    assert s["properties"]["items"]["items"]["additionalProperties"] is False


async def test_rate_limit_retries_honouring_retry_after() -> None:
    rec = Recorder(j(429, {"error": {"message": "slow down"}}, {"retry-after": "2"}), j(200, ok_body()))
    c, sleeps = client(rec)
    assert (await c.chat(MSGS)).content == "hello"
    assert sleeps == [2.0] and len(rec.requests) == 2


async def test_persistent_rate_limit_raises_with_retry_after() -> None:
    rec = Recorder(j(429, {"error": {"message": "limit"}}, {"retry-after": "3"}))
    c, _ = client(rec, max_retries=2)
    with pytest.raises(LLMRateLimitError) as ei:
        await c.chat(MSGS)
    assert ei.value.retry_after == 3.0 and len(rec.requests) == 3


async def test_huge_retry_after_fails_fast() -> None:
    rec = Recorder(j(429, {"error": {"message": "daily limit"}}, {"retry-after": "3600"}))
    c, sleeps = client(rec)
    with pytest.raises(LLMRateLimitError):
        await c.chat(MSGS)
    assert sleeps == [] and len(rec.requests) == 1


@pytest.mark.parametrize("status", [401, 403])
async def test_auth_failure_not_retried(status) -> None:
    rec = Recorder(j(status, {"error": {"message": "Invalid API Key", "type": "invalid_request_error"}}))
    c, _ = client(rec)
    with pytest.raises(LLMAuthError):
        await c.chat(MSGS)
    assert len(rec.requests) == 1


async def test_unavailable_model_404() -> None:
    rec = Recorder(j(404, {"error": {"message": "The model `x` does not exist", "type": "invalid_request_error"}}))
    c, _ = client(rec)
    with pytest.raises(LLMModelUnavailableError):
        await c.chat(MSGS)
    assert len(rec.requests) == 1


async def test_bad_request_not_retried() -> None:
    rec = Recorder(j(400, {"error": {"message": "bad param"}}))
    c, _ = client(rec)
    with pytest.raises(LLMBadRequestError, match="bad param"):
        await c.chat(MSGS)
    assert len(rec.requests) == 1


async def test_server_error_retried_then_succeeds() -> None:
    rec = Recorder(j(503, {"error": {"message": "overloaded"}}), j(200, ok_body()))
    c, sleeps = client(rec)
    assert (await c.chat(MSGS)).content == "hello"
    assert len(sleeps) == 1


async def test_persistent_server_error_raises() -> None:
    rec = Recorder(j(500, {"error": {"message": "boom"}}))
    c, _ = client(rec, max_retries=1)
    with pytest.raises(LLMServerError):
        await c.chat(MSGS)
    assert len(rec.requests) == 2


async def test_timeout_retried_then_raises() -> None:
    rec = Recorder(httpx.ReadTimeout("slow"))
    c, _ = client(rec, max_retries=2)
    with pytest.raises(LLMTimeoutError):
        await c.chat(MSGS)
    assert len(rec.requests) == 3


async def test_missing_api_key_fails_before_any_request() -> None:
    rec = Recorder(j(200, ok_body()))
    c, _ = client(rec, api_key="")
    with pytest.raises(LLMConfigError):
        await c.chat(MSGS)
    assert rec.requests == []


async def test_api_key_never_leaks_into_logs_errors_or_repr(caplog) -> None:
    caplog.set_level(logging.DEBUG)
    rec = Recorder(j(401, {"error": {"message": f"bad key {KEY}"}}))
    c, _ = client(rec)
    with pytest.raises(LLMAuthError) as ei:
        await c.chat(MSGS)
    assert KEY not in str(ei.value)
    assert KEY not in repr(c) and KEY not in caplog.text


async def test_usage_accumulates_and_cost_estimated() -> None:
    rec = Recorder(j(200, ok_body(usage={"prompt_tokens": 1000, "completion_tokens": 500, "total_tokens": 1500})))
    c, _ = client(rec)
    await c.chat(MSGS)
    await c.chat(MSGS)
    assert c.usage.total_tokens == 3000 and c.usage.requests == 2
    assert c.usage.estimated_cost_usd == pytest.approx(2 * (1000 * 0.33 + 500 * 0.71) / 1_000_000)


def test_cost_estimate_table() -> None:
    assert estimate_cost_usd("openai/gpt-oss-120b", 1_000_000, 1_000_000) == pytest.approx(1.04)
    assert estimate_cost_usd("unknown/model", 10, 10) is None


def test_settings_defaults_follow_spec() -> None:
    from app.core.config import Settings

    s = Settings(_env_file=None)
    assert s.groq_base_url == "https://api.groq.com/openai/v1"
    assert s.groq_model == "openai/gpt-oss-120b"


async def test_server_side_tool_validation_failure_is_a_distinct_retryable_error() -> None:
    body = {
        "error": {
            "message": "Tool call validation failed: parameters for tool x did not match schema",
            "type": "invalid_request_error",
            "code": "tool_use_failed",
            "failed_generation": "<tool_call>...",
        }
    }
    rec = Recorder(j(400, body))
    c, _ = client(rec)
    with pytest.raises(LLMToolCallError, match="did not match schema"):
        await c.chat(MSGS, tools=[TOOL])
    assert len(rec.requests) == 1  # not blindly retried at the HTTP layer


async def test_plain_bad_request_is_not_a_tool_call_error() -> None:
    c, _ = client(Recorder(j(400, {"error": {"message": "bad param"}})))
    with pytest.raises(LLMBadRequestError) as ei:
        await c.chat(MSGS)
    assert not isinstance(ei.value, LLMToolCallError)


async def test_cached_prompt_tokens_are_tracked_when_reported() -> None:
    usage = {
        "prompt_tokens": 1000,
        "completion_tokens": 10,
        "total_tokens": 1010,
        "prompt_tokens_details": {"cached_tokens": 800},
    }
    c, _ = client(Recorder(j(200, ok_body(usage=usage))))
    res = await c.chat(MSGS)
    assert res.usage.cached_tokens == 800 and c.usage.cached_tokens == 800
    plain, _ = client(Recorder(j(200, ok_body())))
    assert (await plain.chat(MSGS)).usage.cached_tokens == 0


async def test_reasoning_effort_is_only_sent_when_configured() -> None:
    rec = Recorder(j(200, ok_body()))
    c, _ = client(rec, reasoning_effort="low")
    await c.chat(MSGS)
    assert json.loads(rec.requests[0].content)["reasoning_effort"] == "low"
    rec2 = Recorder(j(200, ok_body()))
    c2, _ = client(rec2)
    await c2.chat(MSGS)
    assert "reasoning_effort" not in json.loads(rec2.requests[0].content)


async def test_rate_limits_get_their_own_larger_retry_budget() -> None:
    limited = j(429, {"error": {"message": "TPM"}}, {"retry-after": "4"})
    rec = Recorder(limited, limited, limited, j(200, ok_body()))
    c, sleeps = client(rec, max_retries=1, rate_limit_retries=4)
    assert (await c.chat(MSGS)).content == "hello"
    assert sleeps == [4.0, 4.0, 4.0] and len(rec.requests) == 4


async def test_rate_limit_budget_is_still_bounded() -> None:
    rec = Recorder(j(429, {"error": {"message": "TPM"}}, {"retry-after": "1"}))
    c, _ = client(rec, max_retries=1, rate_limit_retries=2)
    with pytest.raises(LLMRateLimitError):
        await c.chat(MSGS)
    assert len(rec.requests) == 3  # first try + 2 rate-limit retries


async def test_server_errors_keep_the_smaller_budget() -> None:
    rec = Recorder(j(503, {"error": {"message": "x"}}))
    c, _ = client(rec, max_retries=1, rate_limit_retries=5)
    with pytest.raises(LLMServerError):
        await c.chat(MSGS)
    assert len(rec.requests) == 2


def test_regular_test_environment_has_no_groq_keys() -> None:
    """Guard: the default suite must never be able to spend real credits."""
    from app.core.config import Settings

    assert Settings().all_groq_keys == []
