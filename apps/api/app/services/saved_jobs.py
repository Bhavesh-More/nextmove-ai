import uuid
from typing import Literal

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models import Job, SavedJob

SavedStatus = Literal["saved", "applied", "interviewing", "offer", "rejected"]


class JobNotFoundError(LookupError):
    pass


class SavedJobService:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._sf = session_factory

    async def save(self, user_id: uuid.UUID, job_id: uuid.UUID) -> tuple[SavedJob, bool]:
        """Returns (row, created). Idempotent."""
        async with self._sf() as s:
            if (await s.execute(select(Job.id).where(Job.id == job_id))).scalar_one_or_none() is None:
                raise JobNotFoundError(str(job_id))
            res = await s.execute(
                insert(SavedJob).values(user_id=user_id, job_id=job_id)
                .on_conflict_do_nothing(constraint="uq_saved_user_job").returning(SavedJob.id)
            )  # fmt: skip
            created = res.scalar_one_or_none() is not None
            await s.commit()
            row = (
                await s.execute(select(SavedJob).where(SavedJob.user_id == user_id, SavedJob.job_id == job_id))
            ).scalar_one()
            return row, created

    async def list(self, user_id: uuid.UUID) -> list[tuple[SavedJob, Job]]:
        async with self._sf() as s:
            rows = await s.execute(
                select(SavedJob, Job).join(Job, Job.id == SavedJob.job_id)
                .where(SavedJob.user_id == user_id).order_by(SavedJob.created_at.desc())
            )  # fmt: skip
            return [(a, b) for a, b in rows.all()]

    async def remove(self, user_id: uuid.UUID, job_id: uuid.UUID) -> bool:
        async with self._sf() as s:
            res = await s.execute(delete(SavedJob).where(SavedJob.user_id == user_id, SavedJob.job_id == job_id))
            await s.commit()
            return (getattr(res, "rowcount", 0) or 0) > 0

    async def set_status(self, user_id: uuid.UUID, job_id: uuid.UUID, status: SavedStatus) -> SavedJob | None:
        async with self._sf() as s:
            row = (
                await s.execute(select(SavedJob).where(SavedJob.user_id == user_id, SavedJob.job_id == job_id))
            ).scalar_one_or_none()
            if row is None:
                return None
            row.status = status
            await s.commit()
            return row
