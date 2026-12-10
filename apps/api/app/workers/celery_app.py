import asyncio
import uuid

from celery import Celery

from app.core.config import get_settings
from app.database.session import make_engine, make_session_factory
from app.services.resume_processor import ResumeProcessor
from app.services.storage import LocalFileStorage

settings = get_settings()
celery_app = Celery(
    "nextmove",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.workers.tasks"],
)
celery_app.conf.beat_schedule = {
    "ingest-demo-jobs-daily": {"task": "jobs.ingest_demo", "schedule": 24 * 60 * 60.0},
    "ingest-live-jobs-6h": {"task": "jobs.ingest_live", "schedule": 6 * 60 * 60.0},
}
celery_app.conf.update(task_acks_late=True, task_time_limit=120, broker_connection_retry_on_startup=True)


@celery_app.task(  # type: ignore[untyped-decorator]
    name="resumes.parse", autoretry_for=(ConnectionError,), max_retries=3, retry_backoff=True
)
def parse_resume(resume_id: str) -> None:
    async def run() -> None:
        engine = make_engine()
        try:
            processor = ResumeProcessor(make_session_factory(engine), LocalFileStorage(settings.storage_dir))
            await processor.process(uuid.UUID(resume_id))
        finally:
            await engine.dispose()

    asyncio.run(run())


class CeleryResumeQueue:
    def enqueue_resume_parse(self, resume_id: str) -> None:
        parse_resume.delay(resume_id)


class CeleryEvaluationQueue:
    def enqueue_evaluation(self, run_id: str) -> None:
        celery_app.send_task("evaluation.run", args=[run_id])
