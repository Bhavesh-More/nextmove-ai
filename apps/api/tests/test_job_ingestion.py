import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select

from app.core.config import Settings
from app.database.session import make_engine, make_session_factory
from app.ingestion.providers import JobProvider, ProviderError, RawJob
from app.ingestion.service import IngestionService, SourceInfo
from app.models import Job, JobSource

TEST_DB = "postgresql+asyncpg://nextmove:nextmove@localhost:5432/nextmove_test"
T0 = datetime(2026, 1, 1, tzinfo=UTC)
TOKEN = {"v": "x"}  # unique per test so cross-source dedupe never couples tests


class ListProvider:
    def __init__(self, jobs: list[RawJob]) -> None:
        self.jobs = jobs

    async def fetch(self) -> list[RawJob]:
        return self.jobs


class FailingProvider:
    async def fetch(self) -> list[RawJob]:
        raise ProviderError("feed unreachable")


def raw(i: str = "1", **kw) -> RawJob:
    base = dict(
        external_id=i,
        title="Backend Engineer",
        company=f"Demo Co {TOKEN['v']}",
        description="Requirements\n- Python\n- PostgreSQL\nNice to have\n- Kafka",
        location="Pune, India",
        employment_type="Full-time",
        experience="2-4 years",
        url=f"https://jobs.demo.test/{TOKEN['v']}/{i}",
    )
    base.update(kw)
    return RawJob(**base)


@pytest.fixture
async def svc(migrated_db):
    TOKEN["v"] = uuid.uuid4().hex[:10]
    engine = make_engine(TEST_DB)
    sf = make_session_factory(engine)
    yield IngestionService(sf), sf
    await engine.dispose()


def source() -> SourceInfo:
    return SourceInfo(name=f"src-{uuid.uuid4().hex[:8]}", kind="json", is_demo=True)


async def count(sf, src_name: str, **filters) -> int:
    async with sf() as s:
        q = select(func.count()).select_from(Job).join(JobSource).where(JobSource.name == src_name)
        for k, v in filters.items():
            q = q.where(getattr(Job, k) == v)
        return (await s.execute(q)).scalar_one()


async def test_creates_normalized_job(svc) -> None:
    service, sf = svc
    src = source()
    report = await service.ingest(src, ListProvider([raw()]), now=T0)
    assert (report.created, report.updated, report.unchanged) == (1, 0, 0)
    async with sf() as s:
        job = (await s.execute(select(Job).join(JobSource).where(JobSource.name == src.name))).scalar_one()
    assert job.title == "Backend Engineer"
    assert job.employment_type == "full_time"
    assert job.city == "Pune" and job.work_mode == "onsite"
    assert (job.experience_min_years, job.experience_max_years) == (2, 4)
    assert {"python", "postgresql"} <= set(job.required_skills)
    assert "kafka" in job.preferred_skills
    assert job.is_demo is True
    assert job.status == "active"
    assert len(job.canonical_url_hash) == 64
    assert report.changed_job_ids == [job.id]


async def test_rerun_unchanged_does_not_flag_for_reembedding(svc) -> None:
    service, sf = svc
    src = source()
    await service.ingest(src, ListProvider([raw()]), now=T0)
    report = await service.ingest(src, ListProvider([raw()]), now=T0 + timedelta(days=1))
    assert (report.created, report.updated, report.unchanged) == (0, 0, 1)
    assert report.changed_job_ids == []
    async with sf() as s:
        job = (await s.execute(select(Job).join(JobSource).where(JobSource.name == src.name))).scalar_one()
    assert job.last_seen_at == T0 + timedelta(days=1)  # freshness tracked
    assert job.first_seen_at == T0


async def test_changed_listing_is_updated_in_place(svc) -> None:
    service, sf = svc
    src = source()
    await service.ingest(src, ListProvider([raw()]), now=T0)
    report = await service.ingest(
        src, ListProvider([raw(description="Requirements\n- Go\n- Docker")]), now=T0
    )
    assert (report.created, report.updated) == (0, 1)
    assert len(report.changed_job_ids) == 1
    assert await count(sf, src.name) == 1
    async with sf() as s:
        job = (await s.execute(select(Job).join(JobSource).where(JobSource.name == src.name))).scalar_one()
    assert {"go", "docker"} <= set(job.required_skills)


async def test_duplicate_url_within_batch_is_collapsed(svc) -> None:
    service, sf = svc
    src = source()
    a = raw("1", url=f"https://jobs.demo.test/{TOKEN['v']}/x?utm_source=a")
    b = raw("2", url=f"https://jobs.demo.test/{TOKEN['v']}/x?utm_source=b")
    report = await service.ingest(src, ListProvider([a, b]), now=T0)
    assert report.created == 1 and report.duplicates == 1
    assert await count(sf, src.name) == 1


async def test_cross_source_duplicate_is_detected(svc) -> None:
    service, sf = svc
    s1, s2 = source(), source()
    await service.ingest(
        s1, ListProvider([raw("1", url=f"https://jobs.demo.test/{TOKEN['v']}/same")]), now=T0
    )
    report = await service.ingest(
        s2, ListProvider([raw("zz", url=f"https://jobs.demo.test/{TOKEN['v']}/same")]), now=T0
    )
    assert report.created == 0 and report.duplicates == 1
    assert await count(sf, s2.name) == 0


async def test_same_company_title_location_different_url_is_duplicate(svc) -> None:
    service, _ = svc
    src = source()
    company = f"Dup{uuid.uuid4().hex[:6]}"
    report = await service.ingest(
        src,
        ListProvider(
            [raw("1", company=company), raw("2", company=company, url=f"https://other.test/{TOKEN['v']}/2")]
        ),
        now=T0,
    )
    assert report.created == 1 and report.duplicates == 1


async def test_invalid_rows_reported_but_batch_continues(svc) -> None:
    service, sf = svc
    src = source()
    bad = raw("2", title="")
    report = await service.ingest(src, ListProvider([raw("1"), bad]), now=T0)
    assert report.created == 1
    assert len(report.errors) == 1 and report.errors[0].external_id == "2"
    assert "title" in report.errors[0].message


async def test_missing_jobs_expire_on_full_snapshot(svc) -> None:
    service, sf = svc
    src = source()
    await service.ingest(src, ListProvider([raw("1"), raw("2", title="Data Engineer")]), now=T0)
    report = await service.ingest(src, ListProvider([raw("1")]), now=T0 + timedelta(days=2))
    assert report.expired == 1
    assert await count(sf, src.name, status="expired") == 1
    assert await count(sf, src.name, status="active") == 1


async def test_partial_snapshot_does_not_expire(svc) -> None:
    service, sf = svc
    src = source()
    await service.ingest(src, ListProvider([raw("1"), raw("2", title="Data Engineer")]), now=T0)
    report = await service.ingest(src, ListProvider([raw("1")]), full_snapshot=False, now=T0)
    assert report.expired == 0
    assert await count(sf, src.name, status="active") == 2


async def test_expired_job_reactivates_when_seen_again(svc) -> None:
    service, sf = svc
    src = source()
    await service.ingest(src, ListProvider([raw("1")]), now=T0)
    await service.ingest(src, ListProvider([]), now=T0 + timedelta(days=1))
    assert await count(sf, src.name, status="expired") == 1
    report = await service.ingest(src, ListProvider([raw("1")]), now=T0 + timedelta(days=2))
    assert await count(sf, src.name, status="active") == 1
    assert len(report.changed_job_ids) == 1  # status change counts as a change


async def test_provider_failure_raises_and_expires_nothing(svc) -> None:
    service, sf = svc
    src = source()
    await service.ingest(src, ListProvider([raw("1")]), now=T0)
    with pytest.raises(ProviderError):
        await service.ingest(src, FailingProvider(), now=T0 + timedelta(days=3))
    assert await count(sf, src.name, status="active") == 1


async def test_listing_with_past_expiry_date_is_marked_expired(svc) -> None:
    service, sf = svc
    src = source()
    await service.ingest(src, ListProvider([raw("1", expires_at="2025-12-31")]), now=T0)
    assert await count(sf, src.name, status="expired") == 1


async def test_job_source_is_tracked(svc) -> None:
    service, sf = svc
    src = source()
    await service.ingest(src, ListProvider([raw()]), now=T0)
    async with sf() as s:
        row = (await s.execute(select(JobSource).where(JobSource.name == src.name))).scalar_one()
    assert row.kind == "json" and row.is_demo is True and row.last_run_at == T0


def test_provider_protocol_satisfied() -> None:
    p: JobProvider = ListProvider([])
    assert p is not None
    _ = Settings
