import logging
from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from typing import Any

import redis.asyncio as redis
from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.agents.context import Services
from app.agents.service import AgentService
from app.agents.tools import build_registry
from app.api import agent, drafts, evaluations, health, jobs, preferences, profile, recommendations, resumes, saved
from app.core.config import Settings, get_settings
from app.core.errors import register_error_handlers
from app.core.middleware import RequestContextMiddleware
from app.database.session import make_engine, make_session_factory
from app.evaluation.runner import EvaluationRunner
from app.evaluation.service import EvaluationQueue, EvaluationService
from app.llm.base import ChatModel
from app.llm.groq import GroqClient
from app.retrieval.embeddings import Embedder, SentenceTransformerEmbedder
from app.retrieval.rerank import CrossEncoderReranker
from app.retrieval.search import SearchService
from app.services.preferences import PreferenceService
from app.services.queue import ResumeQueue
from app.services.recommendations import RecommendationService
from app.services.resume_processor import ResumeProcessor
from app.services.saved_jobs import SavedJobService
from app.services.storage import LocalFileStorage
from app.tailoring.fit_service import FitService
from app.tailoring.service import TailoringService


def create_app(
    settings: Settings | None = None,
    extra_routers: Sequence[APIRouter] = (),
    resume_queue: ResumeQueue | None = None,
    embedder: Embedder | None = None,
    llm: ChatModel | None = None,
    eval_queue: EvaluationQueue | None = None,
) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.engine = make_engine(settings.database_url)
        app.state.session_factory = make_session_factory(app.state.engine)
        app.state.storage = storage
        app.state.resume_processor = ResumeProcessor(app.state.session_factory, storage)
        app.state.embedder = embedder or SentenceTransformerEmbedder(settings.embedding_model)
        reranker = CrossEncoderReranker(settings.cross_encoder_model) if settings.enable_rerank else None
        app.state.search = SearchService(app.state.session_factory, app.state.embedder, reranker)
        app.state.saved_jobs = SavedJobService(app.state.session_factory)
        app.state.preferences = PreferenceService(app.state.session_factory)
        app.state.recommendations = RecommendationService(
            app.state.session_factory, app.state.search, app.state.preferences
        )
        chat_model: Any = llm or GroqClient(
            api_keys=settings.all_groq_keys,
            base_url=settings.groq_base_url,
            model=settings.groq_model,
            reasoning_effort=settings.groq_reasoning_effort,
            rate_limit_retries=4,
        )
        app.state.llm = chat_model
        app.state.tailoring = TailoringService(app.state.session_factory, chat_model)
        app.state.fit = FitService(app.state.session_factory)
        app.state.agent_services = Services(
            app.state.session_factory,
            app.state.search,
            app.state.recommendations,
            app.state.preferences,
            app.state.saved_jobs,
            app.state.tailoring,
        )
        app.state.agent = None
        checkpoint_pool = AsyncConnectionPool(
            settings.database_url.replace("postgresql+asyncpg://", "postgresql://"),
            min_size=1, max_size=5, open=False,
            kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
        )  # fmt: skip
        try:
            await checkpoint_pool.open(wait=True, timeout=5)
            checkpointer = AsyncPostgresSaver(checkpoint_pool)  # type: ignore[arg-type]
            await checkpointer.setup()  # LangGraph owns its checkpoint tables
            app.state.agent = AgentService(
                app.state.session_factory, chat_model, build_registry(), app.state.agent_services, checkpointer
            )
        except Exception:
            # The API must still boot (and report not-ready) when Postgres is down.
            logging.getLogger("nextmove").exception("agent checkpointer unavailable; agent endpoints disabled")
        llm_configured = llm is not None or bool(settings.all_groq_keys)
        app.state.evaluation_service = EvaluationService(
            app.state.session_factory,
            EvaluationRunner(
                app.state.session_factory, app.state.search, app.state.recommendations,
                app.state.agent if llm_configured else None,
            ),
            eval_queue or _celery_eval_queue(),
        )  # fmt: skip
        app.state.resume_queue = resume_queue or _celery_queue()
        app.state.redis = redis.from_url(settings.redis_url, socket_connect_timeout=1)
        try:
            yield
        finally:
            await app.state.redis.aclose()
            await checkpoint_pool.close()
            await app.state.engine.dispose()

    storage = LocalFileStorage(settings.storage_dir)
    app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
    app.state.settings = settings

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )
    app.add_middleware(RequestContextMiddleware)
    register_error_handlers(app)

    app.include_router(health.router)
    app.include_router(profile.router, prefix=settings.api_v1_prefix)
    app.include_router(resumes.router, prefix=settings.api_v1_prefix)
    app.include_router(jobs.router, prefix=settings.api_v1_prefix)
    app.include_router(preferences.router, prefix=settings.api_v1_prefix)
    app.include_router(recommendations.router, prefix=settings.api_v1_prefix)
    app.include_router(saved.router, prefix=settings.api_v1_prefix)
    app.include_router(agent.router, prefix=settings.api_v1_prefix)
    app.include_router(drafts.router, prefix=settings.api_v1_prefix)
    app.include_router(evaluations.router, prefix=settings.api_v1_prefix)
    for router in extra_routers:
        app.include_router(router)
    return app


def app_factory() -> FastAPI:
    return create_app()


def _celery_queue() -> ResumeQueue:
    from app.workers.celery_app import CeleryResumeQueue

    return CeleryResumeQueue()


def _celery_eval_queue() -> EvaluationQueue:
    from app.workers.celery_app import CeleryEvaluationQueue

    return CeleryEvaluationQueue()
