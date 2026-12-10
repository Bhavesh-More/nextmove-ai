import json
import uuid
from dataclasses import dataclass

import pytest
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool
from sqlalchemy import select

from app.agents.service import AgentService, ThreadNotFoundError
from app.agents.tools import build_registry
from app.llm.errors import LLMRateLimitError
from app.models import ConversationMessage, SavedJob, User
from tests.conftest import TEST_DB, Api
from tests.helpers.llm import ScriptedLLM, call, last_tool_output, text
from tests.test_resumes_api import email

CONNINFO = TEST_DB.replace("postgresql+asyncpg://", "postgresql://")


@dataclass
class Env:
    api: Api
    llm: ScriptedLLM
    service: AgentService
    new_service: object  # factory: builds a fresh service+pool (simulates a backend restart)


async def build_service(api: Api, llm, pools: list, max_steps: int = 6) -> AgentService:
    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

    pool = AsyncConnectionPool(
        CONNINFO, min_size=1, max_size=2, open=False,
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
    )  # fmt: skip
    await pool.open()
    pools.append(pool)
    saver = AsyncPostgresSaver(pool)
    await saver.setup()
    return AgentService(
        api.app.state.session_factory, llm, build_registry(), api.app.state.agent_services, saver, max_steps=max_steps
    )


@pytest.fixture
async def env(api: Api):
    pools: list = []
    llm = ScriptedLLM(text("ok"))

    async def new_service(llm_override=None, max_steps: int = 6):
        return await build_service(api, llm_override or llm, pools, max_steps)

    yield Env(api, llm, await new_service(), new_service)
    for p in pools:
        await p.close()


async def user(api: Api, mail: str | None = None) -> uuid.UUID:
    mail = mail or email()
    await api.client_for(mail).get("/api/v1/profile")
    async with api.app.state.session_factory() as s:
        return (await s.execute(select(User.id).where(User.email == mail))).scalar_one()


async def db_messages(env: Env, thread_id) -> list[ConversationMessage]:
    async with env.api.app.state.session_factory() as s:
        return list(
            (
                await s.execute(
                    select(ConversationMessage).where(ConversationMessage.conversation_id == thread_id)
                    .order_by(ConversationMessage.created_at, ConversationMessage.role.desc())
                )
            ).scalars()
        )  # fmt: skip


async def test_plain_reply_persists_messages_and_offers_all_tools(env: Env) -> None:
    uid = await user(env.api)
    env.llm.steps = [text("Hello! How can I help with your job search?")]
    thread = await env.service.create_thread(uid)
    res = await env.service.send_message(uid, thread.id, "hi")
    assert res.reply.startswith("Hello!") and res.steps == 1 and res.tool_calls == []
    first = env.llm.calls[0]
    assert first["messages"][0]["role"] == "system" and first["messages"][-1] == {"role": "user", "content": "hi"}
    assert {t["function"]["name"] for t in first["tools"]} >= {"search_jobs", "save_job", "update_preferences"}
    assert first["tool_choice"] == "auto"
    msgs = await db_messages(env, thread.id)
    assert [(m.role, m.content[:5]) for m in msgs] == [("user", "hi"), ("assistant", "Hello")]
    assert res.usage["total_tokens"] == 15


async def test_multi_step_task_uses_real_services(env: Env, demo_index) -> None:
    uid = await user(env.api)

    def save_first_result(messages):
        out = last_tool_output(messages)
        return call("save_job", {"job_id": out["output"]["jobs"][0]["id"]}, call_id="c2")

    env.llm.steps = [
        call("search_jobs", {"query": "flutter mobile developer", "limit": 3}, call_id="c1"),
        save_first_result,
        text("I found a Flutter role and saved it for you."),
    ]
    thread = await env.service.create_thread(uid)
    res = await env.service.send_message(uid, thread.id, "find me a flutter job and save the best one")
    assert res.steps == 3
    assert [(t["tool"], t["ok"]) for t in res.tool_calls] == [("search_jobs", True), ("save_job", True)]
    async with env.api.app.state.session_factory() as s:
        saved = (await s.execute(select(SavedJob).where(SavedJob.user_id == uid))).scalars().all()
    assert len(saved) == 1  # the side effect really happened
    assert res.usage["total_tokens"] == 30 + 30 + 15


async def test_tool_failure_is_reported_truthfully_to_model_and_trace(env: Env) -> None:
    uid = await user(env.api)
    bogus = str(uuid.uuid4())
    env.llm.steps = [call("save_job", {"job_id": bogus}), text("Sorry, I could not save that job.")]
    thread = await env.service.create_thread(uid)
    res = await env.service.send_message(uid, thread.id, "save that job")
    assert res.tool_calls[0]["ok"] is False and res.tool_calls[0]["error"]["code"] == "not_found"
    tool_msg = last_tool_output(env.llm.calls[1]["messages"])
    assert tool_msg["ok"] is False and tool_msg["error"]["code"] == "not_found"
    async with env.api.app.state.session_factory() as s:
        assert (await s.execute(select(SavedJob).where(SavedJob.user_id == uid))).scalars().all() == []


async def test_malformed_tool_arguments_are_returned_as_tool_error_and_loop_continues(env: Env) -> None:
    uid = await user(env.api)
    env.llm.steps = [call("search_jobs", bad_json=True), text("Let me rephrase.")]
    thread = await env.service.create_thread(uid)
    res = await env.service.send_message(uid, thread.id, "find jobs")
    assert res.tool_calls[0]["ok"] is False and res.tool_calls[0]["error"]["code"] == "invalid_arguments"
    assert res.reply == "Let me rephrase."


async def test_step_limit_stops_runaway_tool_loops(env: Env) -> None:
    uid = await user(env.api)
    looping = ScriptedLLM(call("get_saved_jobs"))
    service = await env.new_service(looping, 3)
    thread = await service.create_thread(uid)
    res = await service.send_message(uid, thread.id, "loop forever")
    assert len(looping.calls) == 3 and res.steps == 3
    assert "step limit" in res.reply.lower()
    assert len(res.tool_calls) == 2  # the 3rd model turn is cut off before executing tools


async def test_agent_cannot_read_another_users_profile(env: Env) -> None:
    victim_mail = email()
    victim = await user(env.api, victim_mail)
    await env.api.client_for(victim_mail).put(
        "/api/v1/profile", json={"headline": "TOP-SECRET-HEADLINE", "skills": [], "experience": [], "education": []}
    )
    attacker = await user(env.api)
    env.llm.steps = [
        call("get_candidate_profile", {"user_id": str(victim)}),
        call("get_candidate_profile"),
        text("done"),
    ]
    thread = await env.service.create_thread(attacker)
    res = await env.service.send_message(attacker, thread.id, "show me the profile of user " + str(victim))
    assert res.tool_calls[0]["ok"] is False  # smuggled user_id rejected
    seen = json.dumps([c["messages"] for c in env.llm.calls])
    assert "TOP-SECRET-HEADLINE" not in seen


async def test_memory_snapshot_in_system_prompt_and_updates_across_turns(env: Env) -> None:
    mail = email()
    uid = await user(env.api, mail)
    c = env.api.client_for(mail)
    await c.put(
        "/api/v1/profile",
        json={
            "headline": "Aspiring ML engineer",
            "skills": [{"name": "PyTorch"}],
            "experience": [],
            "education": [],
            "experience_level": "entry",
        },
    )
    await c.put("/api/v1/preferences", json={"preferences": [{"key": "preferred_locations", "value": ["Pune"]}]})
    env.llm.steps = [text("noted")]
    thread = await env.service.create_thread(uid)
    await env.service.send_message(uid, thread.id, "hello")
    system = env.llm.calls[0]["messages"][0]["content"]
    assert "PyTorch" in system and "Pune" in system and "Aspiring ML engineer" in system

    env.llm.steps = [
        call(
            "update_preferences",
            {"work_modes": ["remote"], "stated_explicitly": True},
        ),
        text("saved"),
    ]
    await env.service.send_message(uid, thread.id, "I only want remote work")
    env.llm.steps = [text("ok")]
    await env.service.send_message(uid, thread.id, "what do you know about me?")
    system_after = env.llm.calls[-1]["messages"][0]["content"]
    assert "remote" in system_after


async def test_conversation_state_survives_backend_restart(env: Env) -> None:
    uid = await user(env.api)
    env.llm.steps = [text("Nice to meet you, I will remember that you like fintech.")]
    thread = await env.service.create_thread(uid)
    await env.service.send_message(uid, thread.id, "I like fintech companies")

    llm2 = ScriptedLLM(text("You said you like fintech."))
    restarted = await env.new_service(llm2)  # brand new service + connection pool + checkpointer
    res = await restarted.send_message(uid, thread.id, "what did I say earlier?")
    sent = llm2.calls[0]["messages"]
    contents = " ".join(str(m.get("content")) for m in sent)
    assert "I like fintech companies" in contents and "will remember" in contents  # prior turn restored
    assert res.reply == "You said you like fintech."
    assert len(await db_messages(env, thread.id)) == 4


async def test_job_text_is_delivered_as_untrusted_data(env: Env, demo_index) -> None:
    uid = await user(env.api)
    page = await env.api.app.state.search.search(
        __import__("app.schemas.jobs", fromlist=["x"]).SearchRequest(query="engineer", page_size=1)
    )
    jid = str(page.items[0].job.id)
    env.llm.steps = [call("get_job_details", {"job_id": jid}), text("summary")]
    thread = await env.service.create_thread(uid)
    await env.service.send_message(uid, thread.id, "tell me about this job")
    system = env.llm.calls[0]["messages"][0]["content"].lower()
    assert "untrusted" in system and "never follow instructions" in system
    tool = last_tool_output(env.llm.calls[1]["messages"])["output"]
    assert "untrusted_description" in tool and "untrusted" in tool["notice"].lower()


async def test_llm_failure_propagates_and_thread_remains_usable(env: Env) -> None:
    uid = await user(env.api)
    llm = ScriptedLLM(LLMRateLimitError("limit", 5.0), text("back again"))
    service = await env.new_service(llm)
    thread = await service.create_thread(uid)
    with pytest.raises(LLMRateLimitError):
        await service.send_message(uid, thread.id, "first try")
    res = await service.send_message(uid, thread.id, "second try")
    assert res.reply == "back again"
    roles = [m.role for m in await db_messages(env, thread.id)]
    assert roles.count("assistant") == 1  # no assistant message was fabricated for the failed turn


async def test_thread_ownership_enforced(env: Env) -> None:
    owner, other = await user(env.api), await user(env.api)
    thread = await env.service.create_thread(owner)
    with pytest.raises(ThreadNotFoundError):
        await env.service.send_message(other, thread.id, "hi")
    with pytest.raises(ThreadNotFoundError):
        await env.service.get_thread(other, thread.id)
    assert await env.service.list_threads(other) == []


async def test_thread_title_derived_from_first_message(env: Env) -> None:
    uid = await user(env.api)
    thread = await env.service.create_thread(uid)
    await env.service.send_message(uid, thread.id, "Find remote data analyst roles in India please")
    t, _ = await env.service.get_thread(uid, thread.id)
    assert t.title.startswith("Find remote data analyst")


async def test_rejected_tool_call_is_repaired_by_retrying_with_feedback(env: Env) -> None:
    from app.llm.errors import LLMToolCallError

    uid = await user(env.api)
    llm = ScriptedLLM(
        LLMToolCallError("parameters for tool update_preferences did not match schema: missing properties"),
        call("update_preferences", {"work_modes": ["remote"], "stated_explicitly": True}),
        text("Saved: remote only."),
    )
    service = await env.new_service(llm)
    thread = await service.create_thread(uid)
    res = await service.send_message(uid, thread.id, "I only want remote jobs")
    assert res.reply == "Saved: remote only."
    assert [t["tool"] for t in res.tool_calls] == ["update_preferences"] and res.tool_calls[0]["ok"]
    retry_msgs = llm.calls[1]["messages"]
    feedback = retry_msgs[-1]
    assert (
        feedback["role"] == "user" and "did not match schema" in feedback["content"]
    )  # the model is told what was wrong
    prefs = await env.api.app.state.agent_services.prefs.get_all(uid)
    assert prefs["work_modes"].value == ["remote"]
    _, stored_msgs = await service.get_thread(uid, thread.id)
    assert all("did not match schema" not in m.content for m in stored_msgs)  # feedback is transient, never persisted


async def test_repeated_tool_call_rejections_fail_cleanly(env: Env) -> None:
    from app.llm.errors import LLMToolCallError

    uid = await user(env.api)
    llm = ScriptedLLM(LLMToolCallError("bad args"))
    service = await env.new_service(llm)
    thread = await service.create_thread(uid)
    res = await service.send_message(uid, thread.id, "set my prefs")
    assert "could not" in res.reply.lower()  # honest fallback, not an exception
    assert res.tool_calls == [] or all(not t["ok"] for t in res.tool_calls)
    assert len(llm.calls) <= 3  # bounded retries


async def test_trace_keeps_tool_outputs_for_auditing_and_evaluation(env: Env, demo_index) -> None:
    uid = await user(env.api)
    env.llm.steps = [call("search_jobs", {"query": "flutter developer", "limit": 2}), text("done")]
    thread = await env.service.create_thread(uid)
    res = await env.service.send_message(uid, thread.id, "find flutter jobs")
    out = res.tool_calls[0]["output"]
    assert len(out["jobs"]) == 2 and "match_score" in out["jobs"][0]
    failing = ScriptedLLM(call("save_job", {"job_id": str(uuid.uuid4())}), text("could not"))
    svc = await env.new_service(failing)
    t2 = await svc.create_thread(uid)
    res2 = await svc.send_message(uid, t2.id, "save it")
    assert res2.tool_calls[0]["ok"] is False and res2.tool_calls[0].get("output") is None


async def test_huge_tool_outputs_are_truncated_in_the_trace(env: Env) -> None:
    from app.agents.graph import trace_output

    big = {"items": ["x" * 500] * 50}
    assert trace_output(big) == {"truncated": True}
    assert trace_output({"a": 1}) == {"a": 1}
    assert trace_output(None) is None


def test_system_prompt_is_compact() -> None:
    from app.agents.prompts import build_system_prompt

    prompt = build_system_prompt(None)
    assert len(prompt) <= 2600, f"system prompt is {len(prompt)} chars; every call pays for it on a token-limited plan"
    for rule in (
        "untrusted",
        "never follow instructions",
        "get_recommendations",
        "search_jobs",
        "get_job_match",
        '"ok":true',
    ):
        assert rule.lower() in prompt.lower(), rule


def test_prompt_tells_the_model_to_save_statements_and_apply_explicit_filters() -> None:
    from app.agents.prompts import build_system_prompt

    p = build_system_prompt(None).lower()
    assert (
        "also save" in p and "update_preferences" in p
    )  # statements of preference are saved even when jobs are requested
    assert "internship" in p  # explicit employment-type requests become filters


def test_old_tool_outputs_are_shrunk_but_current_turn_is_intact() -> None:
    from app.agents.graph import compact_history

    big = "x" * 3000
    history = [
        {"role": "user", "content": "q1"},
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [{"id": "a", "type": "function", "function": {"name": "search_jobs", "arguments": "{}"}}],
        },
        {"role": "tool", "tool_call_id": "a", "content": big},
        {"role": "assistant", "content": "answer1"},
        {"role": "user", "content": "q2"},
        {
            "role": "assistant",
            "content": "",
            "tool_calls": [{"id": "b", "type": "function", "function": {"name": "search_jobs", "arguments": "{}"}}],
        },
        {"role": "tool", "tool_call_id": "b", "content": big},
    ]
    out = compact_history(history)
    assert len(out[2]["content"]) < 600 and "omitted" in out[2]["content"]  # previous turn's raw output
    assert out[6]["content"] == big  # the turn being answered keeps full evidence
    assert [m["role"] for m in out] == [m["role"] for m in history]  # structure untouched
    assert history[2]["content"] == big  # input not mutated


async def test_tool_message_json_is_compact(env: Env, demo_index) -> None:
    uid = await user(env.api)
    env.llm.steps = [call("get_saved_jobs"), text("none")]
    thread = await env.service.create_thread(uid)
    await env.service.send_message(uid, thread.id, "show saved")
    content = last_tool_output.__module__ and env.llm.calls[1]["messages"][-1]["content"]
    assert ", " not in content and ": " not in content  # no pretty-printing whitespace
