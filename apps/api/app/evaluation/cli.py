"""Run an evaluation from the command line and print the JSON report.

PYTHONPATH=. uv run python -m app.evaluation.cli                 # offline, free
PYTHONPATH=. uv run python -m app.evaluation.cli --agent         # BILLABLE: real Groq agent scenarios
"""

import argparse
import asyncio
import json
from contextlib import AsyncExitStack

from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.agents.service import AgentService
from app.agents.tools import build_registry
from app.core.config import get_settings
from app.database.session import make_engine, make_session_factory
from app.evaluation.runner import EvalConfig, EvaluationRunner
from app.llm.groq import GroqClient
from app.retrieval.embeddings import SentenceTransformerEmbedder
from app.retrieval.search import SearchService
from app.services.preferences import PreferenceService
from app.services.recommendations import RecommendationService


async def main(
    include_agent: bool, model: str | None = None, effort: str | None = None, only: list[str] | None = None
) -> None:
    s = get_settings()
    engine = make_engine()
    sf = make_session_factory(engine)
    search = SearchService(sf, SentenceTransformerEmbedder(s.embedding_model))
    recs = RecommendationService(sf, search, PreferenceService(sf))
    async with AsyncExitStack() as stack:
        agent = None
        llm = None
        if include_agent:
            if not s.all_groq_keys:
                raise SystemExit("GROQ_API_KEY is required for --agent")
            from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

            from app.agents.context import Services
            from app.services.saved_jobs import SavedJobService
            from app.tailoring.service import TailoringService

            pool = AsyncConnectionPool(
                s.database_url.replace("postgresql+asyncpg://", "postgresql://"), min_size=1, max_size=3, open=False,
                kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
            )  # fmt: skip
            await pool.open()
            stack.push_async_callback(pool.close)
            saver = AsyncPostgresSaver(pool)  # type: ignore[arg-type]
            await saver.setup()
            llm = GroqClient(
                api_keys=s.all_groq_keys,
                base_url=s.groq_base_url,
                model=model or s.groq_model,
                reasoning_effort=effort or s.groq_reasoning_effort,
                rate_limit_retries=6,
            )
            services = Services(sf, search, recs, PreferenceService(sf), SavedJobService(sf), TailoringService(sf, llm))  # type: ignore[arg-type]
            agent = AgentService(sf, llm, build_registry(), services, saver)
        runner = EvaluationRunner(sf, search, recs, agent)
        report = await runner.run(EvalConfig(include_agent=include_agent, only_scenarios=only))
        out = report.to_dict()
        if llm is not None and isinstance(out["agent"], dict):
            out["agent"]["llm_total_tokens"] = llm.usage.total_tokens
            out["agent"]["estimated_cost_usd"] = llm.usage.estimated_cost_usd
        print(json.dumps(out, indent=1, default=str))
    await engine.dispose()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", action="store_true", help="also run live-LLM agent scenarios (uses Groq credits)")
    ap.add_argument("--model", help="override GROQ_MODEL for this run")
    ap.add_argument("--effort", choices=["low", "medium", "high"], help="gpt-oss reasoning effort")
    ap.add_argument("--only", nargs="+", help="run only these agent scenarios (saves tokens)")
    args = ap.parse_args()
    asyncio.run(main(args.agent, args.model, args.effort, args.only))
