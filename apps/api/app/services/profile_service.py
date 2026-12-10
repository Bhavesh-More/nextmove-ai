import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    CandidateEducation,
    CandidateExperience,
    CandidateProfile,
    CandidateSkill,
)
from app.schemas.profile import ProfileIn


async def get_or_create_profile(session: AsyncSession, user_id: uuid.UUID) -> CandidateProfile:
    profile = (
        await session.execute(select(CandidateProfile).where(CandidateProfile.user_id == user_id))
    ).scalar_one_or_none()
    if profile is None:
        profile = CandidateProfile(user_id=user_id)
        session.add(profile)
        await session.flush()
        await session.refresh(profile)
    return profile


def _dedupe_skills(names: list[str], source: str) -> list[CandidateSkill]:
    seen: dict[str, CandidateSkill] = {}
    for raw in names:
        name = raw.strip()
        if name:
            seen.setdefault(name.lower(), CandidateSkill(name=name, name_key=name.lower(), source=source))
    return list(seen.values())


async def replace_profile(session: AsyncSession, user_id: uuid.UUID, data: ProfileIn) -> CandidateProfile:
    profile = await get_or_create_profile(session, user_id)
    profile.headline = data.headline
    profile.summary = data.summary
    profile.location = data.location
    profile.experience_level = data.experience_level
    profile.career_interests = list(dict.fromkeys(data.career_interests))
    profile.certifications = data.certifications
    profile.projects = data.projects
    # Delete old rows first: otherwise SQLAlchemy may INSERT a same-named skill before the DELETE (unique violation).
    profile.skills.clear()
    await session.flush()
    profile.skills = _dedupe_skills([s.name for s in data.skills], "user")
    profile.experience = [CandidateExperience(position=i, **e.model_dump()) for i, e in enumerate(data.experience)]
    profile.education = [CandidateEducation(position=i, **e.model_dump()) for i, e in enumerate(data.education)]
    await session.flush()
    await session.refresh(profile)
    return profile
