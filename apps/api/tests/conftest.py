import os
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx
import pytest
import pytest_asyncio
from alembic.config import Config
from httpx import ASGITransport
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from alembic import command

TEST_DB_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://nextmove:nextmove@localhost:5432/nextmove_test",
)
# Make sure application code can never touch the dev database during tests.
os.environ["DATABASE_URL"] = TEST_DB_URL
os.environ["APP_ENV"] = "test"
# Never let the regular suite see the real Groq key (it would be read from the repo .env otherwise).
# Opt-in live tests read the key straight from the .env file.
os.environ["GROQ_API_KEY"] = ""
os.environ["GROQ_API_KEYS"] = ""  # rotation keys must never reach the regular suite either

TEST_DB = TEST_DB_URL
API_DIR = Path(__file__).resolve().parent.parent


def alembic_config() -> Config:
    cfg = Config(str(API_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(API_DIR / "alembic"))
    return cfg


@pytest.fixture(scope="session")
def migrated_db() -> str:
    """Reset the test database and migrate to head (sync: alembic uses asyncio.run)."""
    import asyncio

    async def reset() -> None:
        engine = create_async_engine(TEST_DB_URL, isolation_level="AUTOCOMMIT")
        async with engine.connect() as conn:
            await conn.execute(text("DROP SCHEMA public CASCADE"))
            await conn.execute(text("CREATE SCHEMA public"))
        await engine.dispose()

    asyncio.run(reset())
    command.upgrade(alembic_config(), "head")
    return TEST_DB_URL


@pytest_asyncio.fixture(scope="session")
async def engine(migrated_db: str) -> AsyncIterator[AsyncEngine]:
    eng = create_async_engine(migrated_db)
    yield eng
    await eng.dispose()


@pytest.fixture(scope="session")
def embedder():
    """Real local sentence-transformers model (cached after first download)."""
    from app.retrieval.embeddings import SentenceTransformerEmbedder

    return SentenceTransformerEmbedder("sentence-transformers/all-MiniLM-L6-v2")


@dataclass
class DemoIndex:
    ingest_report: Any
    indexed: int
    session_factory: Any
    role_family: dict[str, str]  # job external id -> role family label (benchmark ground truth)


@pytest_asyncio.fixture(scope="session")
async def demo_index(migrated_db: str, embedder) -> AsyncIterator[DemoIndex]:
    """Ingest the labelled demo fixtures once and embed them (shared by retrieval tests)."""
    import json

    from app.database.session import make_engine, make_session_factory
    from app.ingestion.fixtures import DEMO_JOBS_PATH, DEMO_SOURCE_NAME, demo_provider
    from app.ingestion.service import IngestionService, SourceInfo
    from app.retrieval.indexer import JobIndexer

    engine = make_engine(migrated_db)
    sf = make_session_factory(engine)
    report = await IngestionService(sf).ingest(
        SourceInfo(name=DEMO_SOURCE_NAME, kind="json", is_demo=True), demo_provider()
    )
    indexed = await JobIndexer(sf, embedder).index_pending()
    families = {j["id"]: j["role_family"] for j in json.loads(DEMO_JOBS_PATH.read_text())["jobs"]}
    yield DemoIndex(report, indexed, sf, families)
    await engine.dispose()


from app.core.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402


@dataclass
class FakeQueue:
    enqueued: list[str] = field(default_factory=list)

    def enqueue_resume_parse(self, resume_id: str) -> None:
        self.enqueued.append(resume_id)


@dataclass
class Api:
    app: object
    queue: FakeQueue
    client_for: Callable[[str | None], httpx.AsyncClient]


@pytest_asyncio.fixture
async def api(migrated_db: str, tmp_path: Path, embedder) -> AsyncIterator[Api]:
    queue = FakeQueue()
    settings = Settings(database_url=TEST_DB, app_env="test", storage_dir=str(tmp_path), max_resume_size_mb=1)
    app = create_app(settings, resume_queue=queue, embedder=embedder)
    clients: list[httpx.AsyncClient] = []

    def client_for(email: str | None) -> httpx.AsyncClient:
        headers = {"X-Demo-User": email} if email else {}
        c = httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test", headers=headers)
        clients.append(c)
        return c

    async with app.router.lifespan_context(app):
        yield Api(app, queue, client_for)
    for c in clients:
        await c.aclose()
