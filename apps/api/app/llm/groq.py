"""Groq provider adapter (Chat Completions over Groq's OpenAI-compatible endpoint).

Facts from the official docs this relies on (verified when written):
  * base URL https://api.groq.com/openai/v1, `Authorization: Bearer <key>`
  * openai/gpt-oss-120b supports tool use but NOT parallel tool calls
  * strict json_schema structured outputs cannot be combined with tool use or streaming
  * logprobs / logit_bias / top_logprobs / messages[].name are rejected (400); n must be 1
  * 429 carries `retry-after` (seconds)
So the adapter never sends those parameters and never sets `parallel_tool_calls`.
"""

import asyncio
import json
import logging
import time
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

import httpx
from pydantic import BaseModel, ValidationError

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
from app.llm.keys import KeyPool, parse_retry_hint
from app.llm.pricing import estimate_cost_usd

logger = logging.getLogger("nextmove.llm")

STRICT_STRUCTURED_MODELS = {"openai/gpt-oss-20b", "openai/gpt-oss-120b"}
MAX_RETRY_AFTER_S = 30.0


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any] | None
    arguments_error: str | None = None


@dataclass
class UsageTotals:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cached_tokens: int = 0
    requests: int = 0
    estimated_cost_usd: float = 0.0

    def add(self, model: str, prompt: int, completion: int, total: int, cached: int = 0) -> None:
        self.cached_tokens += cached
        self.prompt_tokens += prompt
        self.completion_tokens += completion
        self.total_tokens += total
        self.requests += 1
        self.estimated_cost_usd += estimate_cost_usd(model, prompt, completion) or 0.0


@dataclass
class CallUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cached_tokens: int = 0


@dataclass
class ChatResult:
    content: str | None
    tool_calls: list[ToolCall]
    finish_reason: str | None
    usage: CallUsage
    model: str
    latency_ms: float


@dataclass
class StructuredResult[T: BaseModel]:
    parsed: T
    raw: ChatResult = field(repr=False)


def to_strict_schema(model: type[BaseModel]) -> dict[str, Any]:
    """Pydantic schema -> strict-mode JSON schema (refs inlined, objects closed, all fields required)."""
    schema = model.model_json_schema()
    defs = schema.pop("$defs", {})

    def walk(node: Any) -> Any:
        if isinstance(node, list):
            return [walk(n) for n in node]
        if not isinstance(node, dict):
            return node
        if "$ref" in node:
            return walk(defs[node["$ref"].rsplit("/", 1)[-1]])
        out = {k: walk(v) for k, v in node.items() if k not in {"title", "default"}}
        if out.get("type") == "object" and "properties" in out:
            out["additionalProperties"] = False
            out["required"] = list(out["properties"])
        return out

    result = walk(schema)
    assert isinstance(result, dict)
    return result


class GroqClient:
    def __init__(
        self,
        *,
        api_key: str = "",
        api_keys: Sequence[str] | None = None,
        base_url: str,
        model: str,
        timeout_s: float = 30.0,
        max_retries: int = 2,
        transport: httpx.AsyncBaseTransport | None = None,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        reasoning_effort: str | None = None,
        rate_limit_retries: int | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        # 429s (quota windows) usually clear within seconds or move to another key, so they get their own budget.
        self._rate_limit_retries = max_retries if rate_limit_retries is None else rate_limit_retries
        self._reasoning_effort = reasoning_effort
        keys: list[str] = []
        for k in [api_key, *(api_keys or [])]:
            if k and k.strip() and k.strip() not in keys:
                keys.append(k.strip())
        self._pool = KeyPool(keys, clock)
        self._base_url = base_url.rstrip("/")
        self.model = model
        self._max_retries = max_retries
        self._sleep = sleep
        self._http = httpx.AsyncClient(timeout=timeout_s, transport=transport)
        self.usage = UsageTotals()

    def key_status(self) -> list[dict[str, Any]]:
        """Per-key state (active / cooldown / rejected) for observability. Never contains key material."""
        return self._pool.status()

    def __repr__(self) -> str:
        return f"GroqClient(model={self.model!r}, base_url={self._base_url!r})"

    async def aclose(self) -> None:
        await self._http.aclose()

    # ------------------------------------------------------------------------------------------
    async def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        tools: list[dict[str, Any]] | None = None,
        tool_choice: str | dict[str, Any] | None = None,
        response_format: dict[str, Any] | None = None,
        temperature: float | None = 0.2,
        max_completion_tokens: int | None = None,
    ) -> ChatResult:
        body: dict[str, Any] = {"model": self.model, "messages": messages}
        if tools:
            body["tools"] = tools
            if tool_choice is not None:
                body["tool_choice"] = tool_choice
        if response_format is not None:
            body["response_format"] = response_format
        if self._reasoning_effort:
            body["reasoning_effort"] = self._reasoning_effort  # gpt-oss: low|medium|high
        if temperature is not None:
            body["temperature"] = temperature
        if max_completion_tokens is not None:
            body["max_completion_tokens"] = max_completion_tokens

        started = time.perf_counter()
        data = await self._post("/chat/completions", body)
        latency = (time.perf_counter() - started) * 1000
        result = self._parse(data, latency)
        self.usage.add(
            self.model,
            result.usage.prompt_tokens,
            result.usage.completion_tokens,
            result.usage.total_tokens,
            result.usage.cached_tokens,
        )
        logger.info(
            "groq chat model=%s tokens=%d latency_ms=%.0f tool_calls=%d",
            self.model, result.usage.total_tokens, latency, len(result.tool_calls),
        )  # fmt: skip
        return result

    async def structured[T: BaseModel](
        self,
        messages: list[dict[str, Any]],
        schema: type[T],
        *,
        tools: list[dict[str, Any]] | None = None,
        temperature: float | None = 0.0,
        max_completion_tokens: int | None = None,
    ) -> StructuredResult[T]:
        if tools:
            raise ValueError("Groq does not support structured outputs together with tools")
        response_format = {
            "type": "json_schema",
            "json_schema": {
                "name": schema.__name__,
                "strict": self.model in STRICT_STRUCTURED_MODELS,
                "schema": to_strict_schema(schema),
            },
        }
        raw = await self.chat(
            messages, response_format=response_format, temperature=temperature,
            max_completion_tokens=max_completion_tokens,
        )  # fmt: skip
        if not raw.content:
            raise LLMResponseError("Model returned no content for a structured request")
        try:
            return StructuredResult(schema.model_validate_json(raw.content), raw)
        except ValidationError as exc:
            raise LLMResponseError(f"Structured output failed validation ({exc.error_count()} errors)") from exc

    # ------------------------------------------------------------------------------------------
    async def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        if len(self._pool) == 0:
            raise LLMConfigError("GROQ_API_KEY is not configured")
        attempt = 0
        rl_attempt = 0
        rl_budget = self._rate_limit_retries + (len(self._pool) - 1)  # every key gets a try plus the usual retries
        last_limit_message = "All configured Groq API keys are rate limited"
        waits = 0
        while True:
            picked = self._pool.acquire()
            if picked is None:
                wait = self._pool.seconds_until_available()
                if wait is None:
                    raise LLMAuthError("All configured Groq API keys were rejected")
                if wait > MAX_RETRY_AFTER_S:
                    raise LLMRateLimitError(last_limit_message, wait)
                waits += 1
                if waits > rl_budget + 2:  # safety net: waiting must always make progress
                    raise LLMRateLimitError(last_limit_message, wait)
                await self._sleep(wait)
                continue
            index, key = picked
            headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
            try:
                resp = await self._http.post(self._base_url + path, json=body, headers=headers)
            except httpx.TimeoutException as exc:
                if attempt >= self._max_retries:
                    raise LLMTimeoutError("Request to Groq timed out") from exc
                await self._sleep(self._backoff(attempt))
                attempt += 1
                continue
            except httpx.TransportError as exc:
                if attempt >= self._max_retries:
                    raise LLMServerError(f"Could not reach Groq ({type(exc).__name__})") from exc
                await self._sleep(self._backoff(attempt))
                attempt += 1
                continue

            if resp.status_code == 200:
                try:
                    payload = resp.json()
                except ValueError as exc:
                    raise LLMResponseError("Groq returned a non-JSON body") from exc
                if not isinstance(payload, dict):
                    raise LLMResponseError("Groq returned an unexpected body")
                return payload

            message = self._error_message(resp)
            status = resp.status_code
            if status == 429:
                last_limit_message = message
                header = self._retry_after(resp)
                hint = parse_retry_hint(message)
                cooldown = header if header is not None else hint
                if cooldown is None:
                    cooldown = 3600.0 if "per day" in message.lower() else 60.0
                if rl_attempt >= rl_budget:
                    raise LLMRateLimitError(message, cooldown)
                rl_attempt += 1
                self._pool.mark_limited(index, cooldown)
                logger.warning(
                    "Groq key #%d/%d hit a rate/quota limit (cooldown %.0fs); switching to the next available key",
                    index + 1, len(self._pool), cooldown,
                )  # fmt: skip
                continue
            if status in (500, 502, 503, 504):
                if attempt >= self._max_retries:
                    raise LLMServerError(f"Groq server error {status}: {message}")
                await self._sleep(self._backoff(attempt))
                attempt += 1
                continue
            if status in (401, 403):
                self._pool.mark_invalid(index)
                logger.error(
                    "Groq key #%d/%d was rejected (%d); it will not be used again", index + 1, len(self._pool), status
                )
                if self._pool.seconds_until_available() is None:
                    raise LLMAuthError(f"Groq rejected all configured credentials ({status}): {message}")
                continue
            if status == 404:
                raise LLMModelUnavailableError(f"Model or endpoint not found: {message}")
            if status == 400 and self._is_tool_failure(resp, message):
                raise LLMToolCallError(message)
            raise LLMBadRequestError(f"Groq rejected the request ({status}): {message}")

    @staticmethod
    def _backoff(attempt: int) -> float:
        return float(min(8.0, 0.5 * (2**attempt)))

    @staticmethod
    def _retry_after(resp: httpx.Response) -> float | None:
        try:
            return float(resp.headers["retry-after"])
        except (KeyError, ValueError):
            return None

    @staticmethod
    def _is_tool_failure(resp: httpx.Response, message: str) -> bool:
        try:
            code = resp.json()["error"].get("code")
        except (ValueError, KeyError, TypeError, AttributeError):
            code = None
        return code == "tool_use_failed" or message.lower().startswith("tool call validation failed")

    def _error_message(self, resp: httpx.Response) -> str:
        try:
            msg = str(resp.json()["error"]["message"])
        except (ValueError, KeyError, TypeError):
            msg = resp.text[:200]
        for k in self._pool.all_keys():
            msg = msg.replace(k, "***")
        return msg

    def _parse(self, data: dict[str, Any], latency_ms: float) -> ChatResult:
        try:
            choice = data["choices"][0]
            message = choice["message"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMResponseError("Groq response is missing choices[0].message") from exc
        calls: list[ToolCall] = []
        for raw in message.get("tool_calls") or []:
            try:
                call_id = str(raw["id"])
                name = str(raw["function"]["name"])
                raw_args = raw["function"].get("arguments") or "{}"
            except (KeyError, TypeError) as exc:
                raise LLMResponseError("Groq returned a malformed tool call") from exc
            args: dict[str, Any] | None = None
            err: str | None = None
            try:
                parsed = json.loads(raw_args)
                if isinstance(parsed, dict):
                    args = parsed
                else:
                    err = "Tool arguments must be a JSON object"
            except (json.JSONDecodeError, TypeError):
                err = "Tool arguments were not valid JSON"
            calls.append(ToolCall(call_id, name, args, err))
        u = data.get("usage") or {}
        cached = int((u.get("prompt_tokens_details") or {}).get("cached_tokens") or 0)
        usage = CallUsage(
            int(u.get("prompt_tokens", 0)), int(u.get("completion_tokens", 0)), int(u.get("total_tokens", 0)), cached
        )
        return ChatResult(
            content=message.get("content"), tool_calls=calls, finish_reason=choice.get("finish_reason"),
            usage=usage, model=str(data.get("model", self.model)), latency_ms=latency_ms,
        )  # fmt: skip
