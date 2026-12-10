"""`python -m app.ingestion.sync_cli`: pull real postings from the public feeds into the local database."""

import asyncio
import json

from app.workers.tasks import sync_live_jobs

if __name__ == "__main__":
    print(json.dumps(asyncio.run(sync_live_jobs()), indent=2))  # noqa: T201
