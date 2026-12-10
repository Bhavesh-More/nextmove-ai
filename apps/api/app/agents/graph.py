"""LangGraph agent loop: agent (Groq, tool calling) <-> tools (typed, user-scoped), bounded by max_steps."""

import json
import operator
import uuid
from typing import Annotated, Any, TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agents.context import Services, ToolContext
from app.agents.prompts import LIMIT_REPLY, build_system_prompt
from app.agents.tools import ToolRegistry
from app.llm.base import ChatModel
from app.llm.errors import LLMToolCallError
from app.llm.groq import ChatResult

HISTORY_WINDOW = 40
MAX_TOOL_REPAIRS = 2
TOOL_REPAIR_FAILED_REPLY = (
    "I could not complete that action because I was unable to form a valid request to the tool. "
    "Nothing was changed. Please try rephrasing, or use the profile page directly."
)
MAX_TOOL_CONTENT_CHARS = 6000
MAX_TRACE_OUTPUT_CHARS = 6000


class AgentState(TypedDict):
    messages: Annotated[list[dict[str, Any]], operator.add]
    steps: int
    trace: list[dict[str, Any]]
    usage: dict[str, int]
    arg_errors: dict[str, str]


def repair_history(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Window to the recent past and make sure every assistant tool_call has a tool reply."""
    window = messages[-HISTORY_WINDOW:]
    while window and window[0]["role"] != "user":
        window = window[1:]
    out: list[dict[str, Any]] = []
    for i, m in enumerate(window):
        out.append(m)
        if m["role"] == "assistant" and m.get("tool_calls"):
            answered = {n["tool_call_id"] for n in window[i + 1 :] if n["role"] == "tool"}
            for tc in m["tool_calls"]:
                if tc["id"] not in answered:
                    payload = {"ok": False, "error": {"code": "interrupted", "message": "Tool call was interrupted"}}
                    out.append({"role": "tool", "tool_call_id": tc["id"], "content": json.dumps(payload)})
    return out


OLD_TOOL_OUTPUT_CHARS = 300


def compact_history(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Shrink tool outputs from earlier turns (the answer already summarised them); keep the current turn intact."""
    last_user = max((i for i, m in enumerate(messages) if m["role"] == "user"), default=-1)
    out: list[dict[str, Any]] = []
    for i, m in enumerate(messages):
        if m["role"] == "tool" and i < last_user and len(m["content"]) > OLD_TOOL_OUTPUT_CHARS:
            m = {**m, "content": m["content"][:OLD_TOOL_OUTPUT_CHARS] + " ...[older tool output omitted]"}
        out.append(m)
    return out


def trace_output(output: dict[str, Any] | None) -> dict[str, Any] | None:
    """Tool output kept in the execution trace (for audit/evaluation); oversized payloads are dropped."""
    if output is None:
        return None
    if len(json.dumps(output, default=str)) > MAX_TRACE_OUTPUT_CHARS:
        return {"truncated": True}
    return output


def _tool_content(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, ensure_ascii=False, default=str, separators=(",", ":"))
    if len(raw) <= MAX_TOOL_CONTENT_CHARS:
        return raw
    return json.dumps({"ok": payload.get("ok"), "truncated": True, "partial": raw[: MAX_TOOL_CONTENT_CHARS - 200]})


def build_graph(
    llm: ChatModel, registry: ToolRegistry, services: Services, checkpointer: Any, max_steps: int
) -> CompiledStateGraph[Any, Any, Any, Any]:
    tool_specs = registry.groq_specs()

    def ctx_of(config: RunnableConfig) -> ToolContext:
        return ToolContext(uuid.UUID(config["configurable"]["user_id"]), services)

    async def agent_node(state: AgentState, config: RunnableConfig) -> dict[str, Any]:
        ctx = ctx_of(config)
        profile = await registry.execute(ctx, "get_candidate_profile", {})
        system = {"role": "system", "content": build_system_prompt(profile.output if profile.ok else None)}
        result: ChatResult | None = None
        outgoing = [system, *compact_history(repair_history(state["messages"]))]
        for attempt in range(MAX_TOOL_REPAIRS + 1):
            try:
                result = await llm.chat(outgoing, tools=tool_specs, tool_choice="auto")
                break
            except LLMToolCallError as exc:
                if attempt == MAX_TOOL_REPAIRS:
                    break
                # Transient feedback (not stored in history): tell the model exactly what the API rejected.
                outgoing = [
                    *outgoing,
                    {
                        "role": "user",
                        "content": (
                            f"Your previous tool call was rejected by the API: {exc}. Call the tool again with "
                            "top-level arguments that exactly match its schema, or answer without a tool."
                        ),
                    },
                ]
        if result is None:
            return {
                "messages": [{"role": "assistant", "content": TOOL_REPAIR_FAILED_REPLY}],
                "steps": state["steps"] + 1,
                "usage": dict(state["usage"]),
                "arg_errors": dict(state.get("arg_errors", {})),
            }
        message: dict[str, Any] = {"role": "assistant", "content": result.content or ""}
        arg_errors = dict(state.get("arg_errors", {}))
        if result.tool_calls:
            message["tool_calls"] = []
            for tc in result.tool_calls:
                message["tool_calls"].append(
                    {"id": tc.id, "type": "function",
                     "function": {"name": tc.name, "arguments": json.dumps(tc.arguments or {})}}
                )  # fmt: skip
                if tc.arguments_error:
                    arg_errors[tc.id] = tc.arguments_error
        usage = dict(state["usage"])
        usage["prompt_tokens"] += result.usage.prompt_tokens
        usage["completion_tokens"] += result.usage.completion_tokens
        usage["total_tokens"] += result.usage.total_tokens
        return {"messages": [message], "steps": state["steps"] + 1, "usage": usage, "arg_errors": arg_errors}

    def route(state: AgentState) -> str:
        if not state["messages"][-1].get("tool_calls"):
            return "end"
        return "limit" if state["steps"] >= max_steps else "tools"

    async def tools_node(state: AgentState, config: RunnableConfig) -> dict[str, Any]:
        ctx = ctx_of(config)
        new_messages: list[dict[str, Any]] = []
        trace = list(state["trace"])
        for tc in state["messages"][-1]["tool_calls"]:
            name = tc["function"]["name"]
            args = json.loads(tc["function"]["arguments"] or "{}")
            if (err := state["arg_errors"].get(tc["id"])) is not None:
                payload: dict[str, Any] = {"ok": False, "error": {"code": "invalid_arguments", "message": err}}
                entry = {"ok": False, "error": payload["error"], "latency_ms": 0.0}
            else:
                outcome = await registry.execute(ctx, name, args)
                payload = (
                    {"ok": True, "output": outcome.output} if outcome.ok else {"ok": False, "error": outcome.error}
                )
                entry = {
                    "ok": outcome.ok,
                    "error": outcome.error,
                    "latency_ms": round(outcome.latency_ms, 1),
                    "output": trace_output(outcome.output) if outcome.ok else None,
                }
            trace.append({"tool": name, "arguments": args, "step": state["steps"], **entry})
            new_messages.append({"role": "tool", "tool_call_id": tc["id"], "content": _tool_content(payload)})
        return {"messages": new_messages, "trace": trace}

    async def limit_node(state: AgentState) -> dict[str, Any]:
        skipped = {"ok": False, "error": {"code": "step_limit", "message": "Not executed: step limit reached"}}
        msgs: list[dict[str, Any]] = [
            {"role": "tool", "tool_call_id": tc["id"], "content": json.dumps(skipped)}
            for tc in state["messages"][-1]["tool_calls"]
        ]
        msgs.append({"role": "assistant", "content": LIMIT_REPLY})
        return {"messages": msgs}

    g = StateGraph(AgentState)
    g.add_node("agent", agent_node)
    g.add_node("tools", tools_node)
    g.add_node("limit", limit_node)
    g.set_entry_point("agent")
    g.add_conditional_edges("agent", route, {"end": END, "tools": "tools", "limit": "limit"})
    g.add_edge("tools", "agent")
    g.add_edge("limit", END)
    return g.compile(checkpointer=checkpointer)
