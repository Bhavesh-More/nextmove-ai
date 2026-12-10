from pathlib import Path

from app.ingestion.providers import JsonJobProvider

DEMO_JOBS_PATH = Path(__file__).parent / "demo_jobs.json"
DEMO_SOURCE_NAME = "demo-fixtures"


def demo_provider() -> JsonJobProvider:
    return JsonJobProvider(DEMO_JOBS_PATH.read_bytes())
