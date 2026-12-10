import asyncio

from app.core.config import get_settings
from app.database.session import make_engine, make_session_factory
from app.ingestion.fixtures import DEMO_SOURCE_NAME, demo_provider
from app.ingestion.service import IngestionService, SourceInfo
from app.retrieval.embeddings import SentenceTransformerEmbedder
from app.retrieval.indexer import JobIndexer
from app.workers.celery_app import celery_app


@celery_app.task(name="jobs.ingest_demo")  # type: ignore[untyped-decorator]
def ingest_demo_jobs() -> dict[str, int]:
    """Re-ingest the labelled demonstration fixtures (idempotent; unchanged jobs are not re-embedded)."""

    async def run() -> dict[str, int]:
        engine = make_engine()
        try:
            factory = make_session_factory(engine)
            service = IngestionService(factory)
            report = await service.ingest(
                SourceInfo(name=DEMO_SOURCE_NAME, kind="json", is_demo=True), demo_provider()
            )
            embedder = SentenceTransformerEmbedder(get_settings().embedding_model)
            embedded = await JobIndexer(factory, embedder).index_pending(report.changed_job_ids)
            return {
                "embedded": embedded,
                "created": report.created,
                "updated": report.updated,
                "unchanged": report.unchanged,
                "duplicates": report.duplicates,
                "expired": report.expired,
                "errors": len(report.errors),
            }
        finally:
            await engine.dispose()

    return asyncio.run(run())
