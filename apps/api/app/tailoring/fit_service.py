import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models import CandidateProfile, Job, Resume
from app.tailoring.fit import JobInputs, ResumeFit, analyze_fit
from app.tailoring.service import NotFoundError, ResumeNotReadyError


class FitService:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._sf = session_factory

    async def analyze(self, user_id: uuid.UUID, job_id: uuid.UUID, resume_id: uuid.UUID | None = None) -> ResumeFit:
        async with self._sf() as s:
            job = (await s.execute(select(Job).where(Job.id == job_id))).scalar_one_or_none()
            if job is None:
                raise NotFoundError("job")
            q = select(Resume).where(Resume.user_id == user_id)
            if resume_id is not None:
                q = q.where(Resume.id == resume_id)
            else:
                q = q.where(Resume.status == "parsed")
            resume = (await s.execute(q.order_by(Resume.created_at.desc()).limit(1))).scalar_one_or_none()
            if resume is None:
                raise NotFoundError("resume")
            if resume.status != "parsed" or not resume.raw_text:
                raise ResumeNotReadyError("Resume has not been parsed yet")
            profile = (
                await s.execute(select(CandidateProfile).where(CandidateProfile.user_id == user_id))
            ).scalar_one_or_none()
            skills = {k.name for k in profile.skills} if profile else set()
            return analyze_fit(
                job_id=str(job.id),
                resume_id=str(resume.id),
                job=JobInputs(
                    job.title, job.description, list(job.required_skills), list(job.preferred_skills),
                    job.seniority, job.experience_min_years,
                ),
                raw_text=resume.raw_text,
                profile_skills=skills,
            )  # fmt: skip
