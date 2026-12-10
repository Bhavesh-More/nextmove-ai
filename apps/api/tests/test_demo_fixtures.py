import json
import uuid
from pathlib import Path

from app.database.session import make_engine, make_session_factory
from app.ingestion.fixtures import DEMO_JOBS_PATH, demo_provider
from app.ingestion.service import IngestionService, SourceInfo
from tests.test_job_ingestion import TEST_DB


def test_every_demo_job_is_labelled_and_fictional() -> None:
    data = json.loads(Path(DEMO_JOBS_PATH).read_text())
    assert data["notice"].lower().startswith("demonstration data")
    jobs = data["jobs"]
    assert len(jobs) >= 100
    for j in jobs:
        assert j["description"].startswith("[DEMONSTRATION LISTING"), j["id"]
        assert j["url"].startswith("https://demo.nextmove.invalid/"), j["id"]
    assert len({j["id"] for j in jobs}) == len(jobs)


async def test_demo_fixtures_ingest_cleanly(migrated_db) -> None:
    engine = make_engine(TEST_DB)
    try:
        service = IngestionService(make_session_factory(engine))
        src = SourceInfo(name=f"demo-{uuid.uuid4().hex[:6]}", kind="json", is_demo=True)
        report = await service.ingest(src, demo_provider())
    finally:
        await engine.dispose()
    assert report.errors == []
    assert report.duplicates == 0
    assert report.created >= 100
