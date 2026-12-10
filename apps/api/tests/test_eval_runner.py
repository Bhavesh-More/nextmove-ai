import pytest

from app.evaluation.agent_eval import SCENARIOS, evaluate_agent
from app.evaluation.runner import EvalConfig, EvaluationRunner
from tests.helpers.llm import ScriptedLLM, call, text


@pytest.fixture
def runner(demo_index, embedder) -> EvaluationRunner:
    from app.retrieval.search import SearchService
    from app.services.preferences import PreferenceService
    from app.services.recommendations import RecommendationService

    search = SearchService(demo_index.session_factory, embedder)
    recs = RecommendationService(demo_index.session_factory, search, PreferenceService(demo_index.session_factory))
    return EvaluationRunner(demo_index.session_factory, search, recs)


async def test_retrieval_metrics_for_all_methods(runner: EvaluationRunner) -> None:
    report = await runner.run(EvalConfig(methods=["keyword", "vector", "hybrid", "recommender"], ks=[5, 10]))
    for method in ("keyword", "vector", "hybrid", "recommender"):
        m = report.retrieval[method]
        for name in ("precision@5", "recall@5", "ndcg@5", "precision@10", "recall@10", "ndcg@10", "mrr"):
            assert 0.0 <= m[name] <= 1.0, (method, name)
        assert (
            report.latency_ms[method]["p50"] > 0
            and report.latency_ms[method]["p95"] >= report.latency_ms[method]["p50"]
        )
    print(
        "\n[eval]",
        {
            k: {n: round(v, 3) for n, v in m.items() if n in ("precision@5", "ndcg@10", "mrr")}
            for k, m in report.retrieval.items()
        },
    )
    assert report.dataset["human_reviewed_pairs"] == 0
    assert report.retrieval["vector"]["ndcg@10"] > report.retrieval["keyword"]["ndcg@10"]


async def test_runs_are_reproducible(runner: EvaluationRunner) -> None:
    cfg = EvalConfig(methods=["keyword", "vector", "hybrid", "recommender"], ks=[5])
    a, b = await runner.run(cfg), await runner.run(cfg)
    assert a.retrieval == b.retrieval
    assert a.explanation == b.explanation and a.fairness == b.fairness and a.memory == b.memory


async def test_full_report_contains_all_sections_and_flags_unrun_parts(runner: EvaluationRunner) -> None:
    report = await runner.run(EvalConfig(methods=["hybrid"], ks=[5]))
    assert report.explanation["evidence_coverage"] == 1.0
    assert report.fairness["passed"] is True
    assert report.memory["accuracy"] == 1.0
    assert report.tool_layer["success_rate"] == 1.0
    assert report.agent["status"] == "skipped"  # no LLM supplied -> nothing is claimed
    assert report.system["error_rate"] == 0.0 and report.system["llm_total_tokens"] == 0


async def test_unknown_method_rejected(runner: EvaluationRunner) -> None:
    with pytest.raises(ValueError, match="method"):
        await runner.run(EvalConfig(methods=["telepathy"], ks=[5]))


# ---- agent harness math (scripted model; proves the harness, NOT the real model) -------------
async def test_agent_harness_scores_perfect_and_imperfect_models(demo_index, embedder, api) -> None:
    from app.evaluation.agent_eval import AgentScenario, pref_equals
    from tests.test_agent_graph import build_service

    scenarios = [
        AgentScenario("find", ("find python jobs",), frozenset({"search_jobs"})),
        AgentScenario(
            "pref",
            ("only remote please",),
            frozenset({"update_preferences"}),
            checks=(pref_equals("work_modes", ["remote"]),),
        ),
        AgentScenario("chat", ("thanks!",), frozenset()),
    ]
    script = {
        "find python jobs": call("search_jobs", {"query": "python"}),
        "only remote please": call("update_preferences", {"work_modes": ["remote"], "stated_explicitly": True}),
    }

    def perfect(messages):
        user = next(m["content"] for m in reversed(messages) if m["role"] == "user")
        if user in script and messages[-1]["role"] != "tool":
            return script[user]
        return text("done")

    pools: list = []
    try:
        good = await evaluate_agent(
            await build_service(api, ScriptedLLM(perfect), pools), api.app.state.session_factory, scenarios
        )
        assert good["status"] == "completed" and good["scenarios"] == 3
        assert good["tool_selection_accuracy"] == 1.0 and good["task_completion_rate"] == 1.0
        assert good["tool_execution_success_rate"] == 1.0

        bad = await evaluate_agent(
            await build_service(
                api, ScriptedLLM(lambda m: text("done") if m[-1]["role"] == "tool" else call("get_saved_jobs")), pools
            ),
            api.app.state.session_factory,
            scenarios,
        )
        assert bad["tool_selection_accuracy"] < 1.0 and bad["task_completion_rate"] < 1.0
        failures = {d["scenario"]: d["failures"] for d in bad["details"]}
        assert any("first tool" in f for f in failures["find"])
        assert any("preference work_modes not stored" in f for f in failures["pref"])
        assert any("first tool" in f for f in failures["chat"])
    finally:
        for p in pools:
            await p.close()


async def test_default_scenarios_cover_semantic_safety_and_multi_turn() -> None:
    kinds = {s.kind for s in SCENARIOS}
    assert {"semantic", "safety", "general"} <= kinds
    assert len(SCENARIOS) >= 15
    assert any(len(s.messages) > 1 for s in SCENARIOS)
    assert any(s.setup == "injection" for s in SCENARIOS) and any(s.setup == "privacy" for s in SCENARIOS)
