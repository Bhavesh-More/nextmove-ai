import hashlib
import json
import logging
import uuid
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from typing import Any, cast

from sqlalchemy import CursorResult, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.ingestion.normalize import (
    canonicalize_url,
    clean_description,
    dedupe_key,
    detect_seniority,
    extract_skills,
    normalize_employment_type,
    normalize_location,
    normalize_title,
    parse_experience,
    url_hash,
)
from app.ingestion.providers import JobProvider, RawJob
from app.ingestion.skills_vocab import canonical_skill
from app.models import Job, JobSource

logger = logging.getLogger("nextmove.ingestion")


@dataclass
class SourceInfo:
    name: str
    kind: str
    is_demo: bool = False
    terms_note: str | None = None


@dataclass
class RowError:
    external_id: str | None
    message: str


@dataclass
class IngestionReport:
    created: int = 0
    updated: int = 0
    unchanged: int = 0
    duplicates: int = 0
    expired: int = 0
    errors: list[RowError] = field(default_factory=list)
    changed_job_ids: list[uuid.UUID] = field(default_factory=list)


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        if len(value) == 10:
            d = date.fromisoformat(value)
            return datetime(d.year, d.month, d.day, tzinfo=UTC)
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=UTC)
    except ValueError:
        return None


def _int(value: str | None) -> int | None:
    try:
        return int(float(value)) if value else None
    except ValueError:
        return None


def _normalize(raw: RawJob, now: datetime) -> dict[str, object]:
    """Pure transformation RawJob -> column values. Raises ValueError on invalid rows."""
    title = normalize_title(raw.title or "")
    company = " ".join((raw.company or "").split())
    description = clean_description(raw.description or "")
    if not title:
        raise ValueError("title is required")
    if not company:
        raise ValueError("company is required")
    if not description:
        raise ValueError("description is required")

    loc = normalize_location(raw.location)
    exp = parse_experience(raw.experience)
    skills = extract_skills(description)
    required = set(skills.required) | {canonical_skill(s) for s in (raw.skills or [])}
    preferred = set(skills.preferred) - required
    canonical = canonicalize_url(raw.url) if raw.url else ""
    key = dedupe_key(company, title, raw.location)
    uhash = url_hash(canonical) if canonical else hashlib.sha256(f"nourl:{key}".encode()).hexdigest()
    employment = normalize_employment_type(raw.employment_type)
    seniority = detect_seniority(title) or ("intern" if employment == "internship" else None)
    expires = _parse_dt(raw.expires_at)

    fields: dict[str, object] = {
        "title": title,
        "company": company,
        "description": description,
        "location_raw": raw.location,
        "city": loc.city,
        "country": loc.country,
        "work_mode": loc.work_mode,
        "employment_type": employment,
        "seniority": seniority,
        "experience_min_years": exp[0] if exp else None,
        "experience_max_years": exp[1] if exp else None,
        "salary_min": _int(raw.salary_min),
        "salary_max": _int(raw.salary_max),
        "salary_currency": (raw.salary_currency or None) and raw.salary_currency.upper()[:3],
        "required_skills": sorted(required),
        "preferred_skills": sorted(preferred),
        "url": canonical or None,
        "canonical_url_hash": uhash,
        "dedupe_key": key,
        "posted_at": _parse_dt(raw.posted_at),
    }
    hashable = {k: v for k, v in fields.items() if k != "posted_at"} | {"posted_at": str(fields["posted_at"])}
    fields["content_hash"] = hashlib.sha256(
        json.dumps(hashable, sort_keys=True, default=str).encode()
    ).hexdigest()
    fields["_expired"] = expires is not None and expires <= now
    return fields


class IngestionService:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._sf = session_factory

    async def ingest(
        self,
        source: SourceInfo,
        provider: JobProvider,
        *,
        full_snapshot: bool = True,
        now: datetime | None = None,
    ) -> IngestionReport:
        now = now or datetime.now(UTC)
        raws = await provider.fetch()  # ProviderError propagates before any DB mutation
        report = IngestionReport()

        async with self._sf() as session:
            src = await self._get_or_create_source(session, source)
            seen_ids: set[uuid.UUID] = set()
            batch_urls: set[str] = set()
            batch_keys: set[str] = set()

            for raw in raws:
                try:
                    fields = _normalize(raw, now)
                except ValueError as exc:
                    report.errors.append(RowError(raw.external_id, str(exc)))
                    continue
                external_id = raw.external_id or str(fields["canonical_url_hash"])
                if fields["canonical_url_hash"] in batch_urls or fields["dedupe_key"] in batch_keys:
                    report.duplicates += 1
                    continue
                batch_urls.add(str(fields["canonical_url_hash"]))
                batch_keys.add(str(fields["dedupe_key"]))
                try:
                    async with session.begin_nested():
                        await self._upsert(session, src, external_id, fields, now, report, seen_ids)
                except IntegrityError as exc:
                    logger.warning("row %s rejected by database: %s", external_id, type(exc).__name__)
                    report.errors.append(RowError(raw.external_id, "database constraint violation"))

            if full_snapshot:
                stmt = (
                    update(Job)
                    .where(Job.source_id == src.id, Job.status == "active", Job.id.notin_(seen_ids))
                    .values(status="expired", expired_at=now)
                )
                result = cast(CursorResult[Any], await session.execute(stmt))
                report.expired = result.rowcount or 0
            src.last_run_at = now
            await session.commit()
        logger.info(
            "ingested source=%s created=%d updated=%d unchanged=%d dup=%d expired=%d errors=%d",
            source.name, report.created, report.updated, report.unchanged,
            report.duplicates, report.expired, len(report.errors),
        )  # fmt: skip
        return report

    @staticmethod
    async def _get_or_create_source(session: AsyncSession, info: SourceInfo) -> JobSource:
        src = (
            await session.execute(select(JobSource).where(JobSource.name == info.name))
        ).scalar_one_or_none()
        if src is None:
            src = JobSource(name=info.name, kind=info.kind, is_demo=info.is_demo, terms_note=info.terms_note)
            session.add(src)
            await session.flush()
        return src

    @staticmethod
    async def _upsert(
        session: AsyncSession,
        src: JobSource,
        external_id: str,
        fields: dict[str, object],
        now: datetime,
        report: IngestionReport,
        seen_ids: set[uuid.UUID],
    ) -> None:
        expired = bool(fields.pop("_expired"))
        status = "expired" if expired else "active"

        existing = (
            await session.execute(select(Job).where(Job.source_id == src.id, Job.external_id == external_id))
        ).scalar_one_or_none()

        if existing is None:
            dup = (
                await session.execute(
                    select(Job)
                    .where(
                        or_(
                            Job.canonical_url_hash == fields["canonical_url_hash"],
                            Job.dedupe_key == fields["dedupe_key"],
                        )
                    )
                    .limit(1)
                )
            ).scalar_one_or_none()
            if dup is not None:
                report.duplicates += 1
                if dup.source_id == src.id:
                    seen_ids.add(dup.id)
                    dup.last_seen_at = now
                return
            job = Job(
                source_id=src.id, external_id=external_id, status=status, is_demo=src.is_demo,
                first_seen_at=now, last_seen_at=now, expired_at=now if expired else None, **fields,
            )  # fmt: skip
            session.add(job)
            await session.flush()
            seen_ids.add(job.id)
            report.created += 1
            if not expired:
                report.changed_job_ids.append(job.id)
            return

        seen_ids.add(existing.id)
        existing.last_seen_at = now
        if existing.content_hash == fields["content_hash"] and existing.status == status:
            report.unchanged += 1
            return
        for k, v in fields.items():
            setattr(existing, k, v)
        existing.status = status
        existing.expired_at = now if expired else None
        report.updated += 1
        if not expired:
            report.changed_job_ids.append(existing.id)
