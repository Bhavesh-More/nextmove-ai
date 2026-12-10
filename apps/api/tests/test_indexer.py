import hashlib
import uuid

from sqlalchemy import func, select

from app.database.session import make_engine, make_session_factory
from app.ingestion.providers import RawJob
from app.ingestion.service import IngestionService, SourceInfo
from app.models import Job, JobEmbedding, JobSource
from app.retrieval.indexer import JobIndexer
from tests.test_job_ingestion import TEST_DB, ListProvider


class CountingEmbedder:
    dim = 384
    model_name = "fake-counting"

    def __init__(self) -> None:
        self.texts: list[str] = []

    def embed(self, texts: list[str]) -> list[list[float]]:
        self.texts.extend(texts)
        out = []
        for t in texts:
            h = hashlib.sha256(t.encode()).digest()
            out.append([(h[i % 32] - 128) / 128 for i in range(self.dim)])
        return out


def raw(token: str, desc: str = "Requirements\n- Python") -> RawJob:
    return RawJob(
        external_id="1", title=f"Quasar {token} Engineer", company=f"Co {token}",
        description=desc, location="Pune, India", url=f"https://idx.test/{token}",
    )  # fmt: skip


async def test_embeddings_generated_once_then_only_for_changes(migrated_db) -> None:
    engine = make_engine(TEST_DB)
    sf = make_session_factory(engine)
    token = uuid.uuid4().hex[:8]
    src = SourceInfo(name=f"idx-{token}", kind="json")
    ing = IngestionService(sf)
    emb = CountingEmbedder()
    indexer = JobIndexer(sf, emb)
    try:
        first = await ing.ingest(src, ListProvider([raw(token)]))
        ids = first.changed_job_ids
        assert await indexer.index_pending(ids) == 1
        assert await indexer.index_pending(ids) == 0  # unchanged -> no regeneration

        again = await ing.ingest(src, ListProvider([raw(token)]))  # identical re-ingest
        assert again.changed_job_ids == []
        assert await indexer.index_pending(ids) == 0
        assert len(emb.texts) == 1

        await ing.ingest(src, ListProvider([raw(token, "Requirements\n- Go and Docker")]))
        assert await indexer.index_pending(ids) == 1  # changed content -> re-embedded
        assert len(emb.texts) == 2

        async with sf() as s:
            n = (
                await s.execute(
                    select(func.count())
                    .select_from(JobEmbedding)
                    .join(Job)
                    .join(JobSource)
                    .where(JobSource.name == src.name)
                )
            ).scalar_one()
            row = (
                await s.execute(select(JobEmbedding).join(Job).join(JobSource).where(JobSource.name == src.name))
            ).scalar_one()
        assert n == 1
        assert len(row.embedding) == 384 and row.model.startswith("fake-counting|")
    finally:
        await engine.dispose()


async def test_expired_jobs_are_not_embedded(migrated_db) -> None:
    engine = make_engine(TEST_DB)
    sf = make_session_factory(engine)
    token = uuid.uuid4().hex[:8]
    emb = CountingEmbedder()
    try:
        r = raw(token)
        r.expires_at = "2020-01-01"
        src = SourceInfo(name=f"idx-{token}", kind="json")
        await IngestionService(sf).ingest(src, ListProvider([r]))
        async with sf() as s:
            ids = list((await s.execute(select(Job.id).join(JobSource).where(JobSource.name == src.name))).scalars())
        assert len(ids) == 1
        assert await JobIndexer(sf, emb).index_pending(ids) == 0
        assert emb.texts == []
    finally:
        await engine.dispose()


async def test_demo_jobs_indexed_with_real_model(demo_index) -> None:
    async with demo_index.session_factory() as s:
        n = (await s.execute(select(func.count()).select_from(JobEmbedding))).scalar_one()
    assert n >= 100


def test_embedding_text_is_focused_title_required_skills_and_lead_of_description() -> None:
    from types import SimpleNamespace

    from app.retrieval.embeddings import job_embedding_text

    job = SimpleNamespace(
        title="Backend Engineer", required_skills=["python", "sql"], preferred_skills=["kafka"],
        description="[DEMONSTRATION LISTING - fictional job, not a real opening]\nAbout the role\n" + "word " * 400,
    )  # fmt: skip
    text = job_embedding_text(job)
    assert text.startswith("Backend Engineer. Skills: python, sql.")
    assert "kafka" not in text and "DEMONSTRATION" not in text  # preferred skills and the demo banner add noise
    assert len(text) <= 380  # lead of the description only (long bodies dilute the vector)


async def test_embeddings_from_an_older_text_format_are_regenerated(migrated_db) -> None:
    from sqlalchemy import update

    engine = make_engine(TEST_DB)
    sf = make_session_factory(engine)
    token = uuid.uuid4().hex[:8]
    emb = CountingEmbedder()
    try:
        report = await IngestionService(sf).ingest(
            SourceInfo(name=f"idx-{token}", kind="json"), ListProvider([raw(token)])
        )
        ids = report.changed_job_ids
        indexer = JobIndexer(sf, emb)
        assert await indexer.index_pending(ids) == 1
        async with sf() as s:  # simulate an embedding written before the text format changed
            await s.execute(update(JobEmbedding).where(JobEmbedding.job_id.in_(ids)).values(model="fake-counting"))
            await s.commit()
        assert await indexer.index_pending(ids) == 1  # stale format -> re-embedded even though content is unchanged
        assert await indexer.index_pending(ids) == 0
    finally:
        await engine.dispose()
