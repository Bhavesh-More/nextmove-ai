import copy
from collections.abc import Callable
from typing import Any

from app.llm.groq import CallUsage, ChatResult, StructuredResult, ToolCall


def text(content: str) -> ChatResult:
    return ChatResult(content, [], "stop", CallUsage(10, 5, 15), "scripted", 1.0)


def call(
    name: str, args: dict[str, Any] | None = None, *, call_id: str = "call_1", bad_json: bool = False
) -> ChatResult:
    tc = ToolCall(
        call_id, name, None if bad_json else (args or {}), "Tool arguments were not valid JSON" if bad_json else None
    )
    return ChatResult(None, [tc], "tool_calls", CallUsage(20, 10, 30), "scripted", 1.0)


Step = ChatResult | Exception | Callable[[list[dict[str, Any]]], ChatResult]


class ScriptedLLM:
    """Deterministic stand-in for Groq. Never makes network calls. Last step repeats if exhausted."""

    def __init__(self, *steps: Step) -> None:
        self.steps = list(steps)
        self.calls: list[dict[str, Any]] = []

    def push(self, *steps: Step) -> None:
        self.steps.extend(steps)

    async def chat(self, messages, *, tools=None, tool_choice=None, **_: Any) -> ChatResult:
        self.calls.append({"messages": copy.deepcopy(messages), "tools": tools, "tool_choice": tool_choice})
        step = self.steps.pop(0) if len(self.steps) > 1 else self.steps[0]
        if isinstance(step, Exception):
            raise step
        if callable(step):
            return step(messages)
        return step


def last_tool_output(messages: list[dict[str, Any]]) -> dict[str, Any]:
    import json

    tool_msgs = [m for m in messages if m["role"] == "tool"]
    return json.loads(tool_msgs[-1]["content"])


class ScriptedStructuredLLM(ScriptedLLM):
    """Adds `structured()` for services that request schema-constrained output."""

    async def structured(self, messages, schema, **_: Any):
        self.calls.append({"messages": copy.deepcopy(messages), "schema": schema.__name__})
        step = self.steps.pop(0) if len(self.steps) > 1 else self.steps[0]
        if isinstance(step, Exception):
            raise step
        return StructuredResult(step, text(""))
