import logging
import uuid

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models import (
    CandidateEducation,
    CandidateExperience,
    CandidateSkill,
    Resume,
    ResumeFact,
)
from app.services.profile_service import get_or_create_profile
from app.services.resume_extraction import (
    EmptyDocumentError,
    PdfParseError,
    extract_pdf_text,
    extract_structured,
)
from app.services.storage import FileStorage

logger = logging.getLogger("nextmove.resume")


class ResumeProcessor:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession], storage: FileStorage) -> None:
        self._sf = session_factory
        self._storage = storage

    async def process(self, resume_id: uuid.UUID) -> None:
        async with self._sf() as session:
            resume = await session.get(Resume, resume_id)
            if resume is None:
                logger.warning("resume %s vanished before processing", resume_id)
                return
            resume.status = "processing"
            await session.commit()

            try:
                data = await self._storage.read(resume.storage_key)
                text = extract_pdf_text(data)
            except (PdfParseError, EmptyDocumentError) as exc:
                await self._fail(session, resume, str(exc))
                return
            except Exception:
                logger.exception("resume %s processing crashed", resume_id)
                await self._fail(session, resume, "Unexpected error while processing resume")
                return

            parsed = extract_structured(text)
            resume.raw_text = text
            resume.facts = (
                [ResumeFact(kind="skill", content=s) for s in parsed.skills]
                + [
                    ResumeFact(
                        kind="experience",
                        content=f"{e.title} at {e.company}",
                        data={"description": e.description, "dates": e.dates},
                    )
                    for e in parsed.experience
                ]
                + [
                    ResumeFact(kind="education", content=f"{e.degree} {e.institution}".strip())
                    for e in parsed.education
                ]
                + [ResumeFact(kind="project", content=p) for p in parsed.projects]
                + [ResumeFact(kind="certification", content=c) for c in parsed.certifications]
            )

            profile = await get_or_create_profile(session, resume.user_id)
            existing = {s.name_key for s in profile.skills}
            for s in parsed.skills:
                if s.lower() not in existing:
                    profile.skills.append(CandidateSkill(name=s, name_key=s.lower(), source="resume"))
                    existing.add(s.lower())
            # Never overwrite sections the user already filled in.
            if not profile.experience:
                profile.experience = [
                    CandidateExperience(
                        position=i, company=e.company, title=e.title, dates=e.dates, description=e.description
                    )
                    for i, e in enumerate(parsed.experience)
                ]
            if not profile.education:
                profile.education = [
                    CandidateEducation(position=i, institution=e.institution, degree=e.degree, dates=e.dates)
                    for i, e in enumerate(parsed.education)
                ]
            if not profile.projects:
                profile.projects = parsed.projects
            if not profile.certifications:
                profile.certifications = parsed.certifications
            resume.status = "parsed"
            resume.error = None
            await session.commit()

    @staticmethod
    async def _fail(session: AsyncSession, resume: Resume, message: str) -> None:
        resume.status = "failed"
        resume.error = message
        await session.commit()
