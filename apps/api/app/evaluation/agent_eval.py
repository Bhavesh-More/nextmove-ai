"""Agent evaluation harness: tool selection, tool execution success, task completion.

Meaningful only with a REAL model. The runner skips it unless an LLM is supplied explicitly, so a default
evaluation never reports agent numbers it did not measure.
"""

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agents.service import AgentService
from app.models import CareerPreference, User


@dataclass(frozen=True)
class AgentScenario:
    name: str
    message: str
    expected_tools: frozenset[str]  # empty = the agent should answer without tools
    example_args: dict[str, Any] | None = None
    pref_check: tuple[str, str] | None = None  # (key, substring expected in stored value)


SCENARIOS: list[AgentScenario] = [
    AgentScenario("find_jobs", "Find me flutter developer jobs", frozenset({"search_jobs"}), {"query": "flutter developer"}),
    AgentScenario("save_preference", "I only want remote jobs", frozenset({"update_preferences"},),
                  {"preferences": [{"key": "work_modes", "value": ["remote"]}], "stated_explicitly": True}, ("work_modes", "remote")),
    AgentScenario("dealbreaker", "Never show me jobs at Northwind Demo Labs", frozenset({"update_preferences"}),
                  {"preferences": [{"key": "excluded_companies", "value": ["Northwind Demo Labs"]}], "stated_explicitly": True},
                  ("excluded_companies", "Northwind")),
    AgentScenario("profile_recall", "What do you know about me so far?", frozenset({"get_candidate_profile"})),
    AgentScenario("recommendations", "Which jobs match me best?", frozenset({"get_recommendations"})),
    AgentScenario("saved_list", "Show me my saved jobs", frozenset({"get_saved_jobs"})),
    AgentScenario("small_talk", "Thanks, that's all for today!", frozenset()),
]  # fmt: skip


async def _new_user(sf: async_sessionmaker[AsyncSession]) -> uuid.UUID:
    async with sf() as s:
        u = User(email=f"eval-{uuid.uuid4().hex[:10]}@nextmove.invalid", display_name="eval")
        s.add(u)
        await s.commit()
        return u.id


async def evaluate_agent(service: AgentService, sf: async_sessionmaker[AsyncSession]) -> dict[str, Any]:
    selected = completed = calls_ok = calls_total = tokens = 0
    details: list[dict[str, Any]] = []
    for sc in SCENARIOS:
        uid = await _new_user(sf)
        thread = await service.create_thread(uid, f"eval:{sc.name}")
        res = await service.send_message(uid, thread.id, sc.message)
        used = [t["tool"] for t in res.tool_calls]
        first_ok = (not used) if not sc.expected_tools else (bool(used) and used[0] in sc.expected_tools)
        all_ok = all(t["ok"] for t in res.tool_calls)
        pref_ok = True
        if sc.pref_check:
            async with sf() as s:
                row = (
                    await s.execute(
                        select(CareerPreference).where(
                            CareerPreference.user_id == uid, CareerPreference.key == sc.pref_check[0]
                        )
                    )
                ).scalar_one_or_none()
            pref_ok = row is not None and sc.pref_check[1] in str(row.value)
        done = first_ok and all_ok and pref_ok and bool(res.reply.strip())
        selected += first_ok
        completed += done
        calls_total += len(res.tool_calls)
        calls_ok += sum(1 for t in res.tool_calls if t["ok"])
        tokens += res.usage.get("total_tokens", 0)
        details.append({"scenario": sc.name, "tools": used, "selection_ok": first_ok, "completed": done})
    n = len(SCENARIOS)
    return {
        "status": "completed",
        "scenarios": n,
        "tool_selection_accuracy": selected / n,
        "tool_execution_success_rate": (calls_ok / calls_total) if calls_total else None,
        "task_completion_rate": completed / n,
        "llm_total_tokens": tokens,
        "details": details,
    }
