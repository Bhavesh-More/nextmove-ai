import json
from pathlib import Path

from app.ingestion.fixtures import DEMO_JOBS_PATH


def test_every_demo_job_is_labelled_and_fictional() -> None:
    data = json.loads(Path(DEMO_JOBS_PATH).read_text())
    assert data["notice"].lower().startswith("demonstration data")
    jobs = data["jobs"]
    assert len(jobs) >= 100
    for j in jobs:
        assert j["description"].startswith("[DEMONSTRATION LISTING"), j["id"]
        assert j["url"].startswith("https://demo.nextmove.invalid/"), j["id"]
    assert len({j["id"] for j in jobs}) == len(jobs)


async def test_demo_fixtures_ingest_cleanly(demo_index) -> None:
    report = demo_index.ingest_report
    assert report.errors == []
    assert report.duplicates == 0
    assert report.created >= 100
