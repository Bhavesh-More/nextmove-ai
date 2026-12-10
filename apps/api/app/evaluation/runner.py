import statistics
import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agents.context import Services, ToolContext
from app.agents.service import AgentService
from app.agents.tools import build_registry
from app.evaluation.agent_eval import evaluate_agent
from app.evaluation.dataset import BenchmarkDataset, Persona, load_benchmark
from app.evaluation.explain_eval import evaluate_explanations
from app.evaluation.fairness import run_fairness_check
from app.evaluation.memory_eval import evaluate_memory
from app.evaluation.metrics import mrr, ndcg_at_k, precision_at_k, recall_at_k
from app.llm.errors import LLMConfigError
from app.models import Job, User
from app.ranking.models import CandidateFacts, PreferenceSet
from app.retrieval.search import SearchService
from app.schemas.jobs import SearchFilters, SearchRequest
from app.services.preferences import PreferenceService
from app.services.recommendations import RecommendationService, job_facts
from app.services.saved_jobs import SavedJobService
from app.tailoring.service import TailoringService

ALL_METHODS = ["keyword", "vector", "hybrid", "recommender"]
POOL = 50


class _NoLLM:
    async def structured(self, *a: Any, **k: Any) -> Any:
        raise LLMConfigError("no LLM in evaluation tool layer")


@dataclass
class EvalConfig:
    methods: list[str] = field(default_factory=lambda: list(ALL_METHODS))
    ks: list[int] = field(default_factory=lambda: [5, 10])
    include_fairness: bool = True
    include_agent: bool = False
    only_scenarios: list[str] | None = None


@dataclass
class RunReport:
    config: dict[str, Any]
    dataset: dict[str, Any]
    retrieval: dict[str, dict[str, float]]
    per_persona: dict[str, dict[str, dict[str, float]]]
    latency_ms: dict[str, dict[str, float]]
    explanation: dict[str, Any]
    fairness: dict[str, Any]
    memory: dict[str, Any]
    tool_layer: dict[str, Any]
    agent: dict[str, Any]
    system: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return self.__dict__.copy()


def _p(values: list[float], q: float) -> float:
    if len(values) == 1:
        return values[0]
    cuts = statistics.quantiles(values, n=100, method="inclusive")
    return cuts[min(98, max(0, int(q) - 1))]


class EvaluationRunner:
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        search: SearchService,
        recs: RecommendationService,
        agent: AgentService | None = None,
    ) -> None:
        self._sf = session_factory
        self._search = search
        self._recs = recs
        self._agent = agent
        self._services = Services(
            session_factory, search, recs, PreferenceService(session_factory), SavedJobService(session_factory),
            TailoringService(session_factory, _NoLLM()),
        )  # fmt: skip

    async def run(self, cfg: EvalConfig) -> RunReport:
        for m in cfg.methods:
            if m not in ALL_METHODS:
                raise ValueError(f"Unknown method: {m}")
        ds = load_benchmark()
        retrieval: dict[str, dict[str, float]] = {}
        per_persona: dict[str, dict[str, dict[str, float]]] = {}
        latency: dict[str, dict[str, float]] = {}
        calls = errors = 0
        for method in cfg.methods:
            agg: dict[str, list[float]] = {}
            lat: list[float] = []
            per_persona[method] = {}
            for persona in ds.personas:
                calls += 1
                try:
                    ranked, ms = await self._rank(method, persona, ds)
                except Exception:
                    errors += 1
                    continue
                lat.append(ms)
                rels = [float(ds.grade(persona.family, ds.job_family[ext])) for ext in ranked]
                ideal = [float(ds.grade(persona.family, f)) for f in ds.job_family.values()]
                total_rel = sum(1 for g in ideal if g > 0)
                row: dict[str, float] = {"mrr": mrr(rels)}
                for k in cfg.ks:
                    row[f"precision@{k}"] = precision_at_k(rels, k)
                    row[f"recall@{k}"] = recall_at_k(rels, k, total_rel)
                    row[f"ndcg@{k}"] = ndcg_at_k(rels, k, ideal=ideal)
                for name, v in row.items():
                    agg.setdefault(name, []).append(v)
                per_persona[method][persona.id] = {n: round(v, 4) for n, v in row.items()}
            retrieval[method] = {n: statistics.fmean(v) for n, v in agg.items()}
            latency[method] = {"p50": _p(lat, 50) if lat else 0.0, "p95": _p(lat, 95) if lat else 0.0}

        triples, fair_jobs = await self._explanation_inputs(ds)
        explanation = evaluate_explanations(triples)
        fairness = run_fairness_check(fair_jobs) if cfg.include_fairness else {"status": "skipped"}
        memory = evaluate_memory()
        tool_layer = await self._tool_layer()

        if cfg.include_agent and self._agent is not None:
            agent = await evaluate_agent(
                self._agent, self._sf, only=set(cfg.only_scenarios) if cfg.only_scenarios else None
            )
        else:
            reason = "agent evaluation not requested" if not cfg.include_agent else "no LLM configured"
            agent = {"status": "skipped", "reason": reason}

        system = {
            "error_rate": errors / calls if calls else 0.0,
            "search_calls": calls,
            "llm_total_tokens": agent.get("llm_total_tokens", 0),
            "estimated_llm_cost_usd": None if agent.get("status") != "completed" else _cost(agent),
            "api_latency": "not measured by this offline run",
        }
        return RunReport(
            config={"methods": cfg.methods, "ks": cfg.ks, "include_fairness": cfg.include_fairness,
                    "include_agent": cfg.include_agent, "embedding_model": self._search._embedder.model_name},
            dataset=ds.stats(), retrieval=retrieval, per_persona=per_persona, latency_ms=latency,
            explanation=explanation, fairness=fairness, memory=memory, tool_layer=tool_layer, agent=agent,
            system=system,
        )  # fmt: skip

    async def _rank(self, method: str, persona: Persona, ds: BenchmarkDataset) -> tuple[list[str], float]:
        started = time.perf_counter()
        if method == "recommender":
            cand = CandidateFacts(frozenset(persona.skills), "", persona.experience_level, persona.interests)
            page = await self._recs.recommend_facts(cand, PreferenceSet(), 1, POOL)
            hits = [i.job for i in page.items]
            ms = (time.perf_counter() - started) * 1000
        else:
            res = await self._search.search(
                SearchRequest(query=persona.query, mode=method, page_size=POOL, filters=SearchFilters())
            )
            hits = [h.job for h in res.items]
            ms = res.latency_ms
        # the benchmark corpus is the labelled demo jobs only
        return [j.external_id for j in hits if j.is_demo and j.external_id in ds.job_family], ms

    async def _explanation_inputs(self, ds: BenchmarkDataset) -> tuple[list[Any], list[Any]]:
        async with self._sf() as s:
            jobs = (
                (
                    await s.execute(
                        select(Job).where(Job.is_demo.is_(True), Job.status == "active").order_by(Job.external_id)
                    )
                )
                .scalars()
                .all()
            )
        facts = [job_facts(j) for j in jobs if j.external_id in ds.job_family]
        cands = [
            CandidateFacts(frozenset(p.skills), "built things with python and docker", p.experience_level, p.interests)
            for p in ds.personas[::4]
        ]
        triples = [(c, PreferenceSet(), j) for c in cands for j in facts]
        return triples, facts[:40]

    async def _tool_layer(self) -> dict[str, Any]:
        email = "eval-system@nextmove.invalid"
        async with self._sf() as s:
            user = (await s.execute(select(User).where(User.email == email))).scalar_one_or_none()
            if user is None:
                user = User(email=email, display_name="evaluation")
                s.add(user)
                await s.commit()
        ctx = ToolContext(user.id, self._services)
        reg = build_registry()
        job_id = None
        results: list[bool] = []
        first = await reg.execute(ctx, "search_jobs", {"query": "engineer", "limit": 1})
        results.append(first.ok)
        if first.ok and first.output and first.output["jobs"]:
            job_id = first.output["jobs"][0]["id"]
        plan: list[tuple[str, dict[str, Any]]] = [
            ("get_candidate_profile", {}),
            ("get_recommendations", {"limit": 3}),
            ("get_saved_jobs", {}),
            ("update_preferences", {"work_modes": ["remote"], "stated_explicitly": True}),
        ]  # fmt: skip
        if job_id:
            plan += [
                ("get_job_details", {"job_id": job_id}),
                ("get_job_match", {"job_id": job_id}),
                ("save_job", {"job_id": job_id}),
            ]
        for name, args in plan:
            results.append((await reg.execute(ctx, name, args)).ok)
        return {"calls": len(results), "success_rate": sum(results) / len(results)}


def _cost(agent: dict[str, Any]) -> float | None:
    return agent.get("estimated_cost_usd")


_ = uuid
