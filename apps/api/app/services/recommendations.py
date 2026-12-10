import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.ingestion.skills_vocab import canonical_skill
from app.models import CandidateProfile, Job, Resume
from app.ranking.explain import explain
from app.ranking.models import CandidateFacts, JobFacts, MatchResult, PreferenceSet
from app.ranking.scoring import score_match
from app.retrieval.search import SearchService
from app.schemas.jobs import JobSummary, SearchFilters, SearchRequest
from app.schemas.matching import (
    EvidenceOut,
    ExplanationLineOut,
    MatchOut,
    RecommendationItem,
    RecommendationPage,
)
from app.services.preferences import PreferenceService, to_preference_set

POOL_PAGES = 2  # candidate pool = 2 x 50 retrieved jobs, then re-scored deterministically


def job_facts(j: Job) -> JobFacts:
    return JobFacts(
        id=j.id, title=j.title, company=j.company, description=j.description, city=j.city,
        country=j.country, work_mode=j.work_mode, employment_type=j.employment_type,
        seniority=j.seniority, experience_min_years=j.experience_min_years,
        experience_max_years=j.experience_max_years, salary_min=j.salary_min, salary_max=j.salary_max,
        required_skills=tuple(j.required_skills), preferred_skills=tuple(j.preferred_skills),
        status=j.status,
    )  # fmt: skip


def to_match_out(job_id: uuid.UUID, r: MatchResult) -> MatchOut:
    def ev(items: list[Any]) -> list[EvidenceOut]:
        return [EvidenceOut(text=i.text, evidence=i.evidence) for i in items]

    return MatchOut(
        job_id=job_id, overall_score=r.overall_score, skills_score=r.skills_score,
        experience_score=r.experience_score, preference_score=r.preference_score,
        seniority_score=r.seniority_score, role_score=r.role_score, location_score=r.location_score,
        work_mode_score=r.work_mode_score, salary_score=r.salary_score,
        matched_skills=r.matched_skills, missing_skills=r.missing_skills,
        unverified_skills=r.unverified_skills, strengths=ev(r.strengths), gaps=ev(r.gaps),
        uncertainties=ev(r.uncertainties), excluded=r.excluded, exclusion_reasons=r.exclusion_reasons,
        explanation=[ExplanationLineOut(kind=x.kind, text=x.text, evidence=x.evidence) for x in explain(r)],
    )  # fmt: skip


class RecommendationService:
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        search: SearchService,
        prefs: PreferenceService,
    ) -> None:
        self._sf = session_factory
        self._search = search
        self._prefs = prefs

    async def _context(self, user_id: uuid.UUID) -> tuple[CandidateFacts, PreferenceSet]:
        async with self._sf() as s:
            profile = (
                await s.execute(select(CandidateProfile).where(CandidateProfile.user_id == user_id))
            ).scalar_one_or_none()
            resume_text = (
                await s.execute(
                    select(Resume.raw_text)
                    .where(Resume.user_id == user_id, Resume.status == "parsed")
                    .order_by(Resume.created_at.desc()).limit(1)
                )
            ).scalar_one_or_none()  # fmt: skip
            prefs = to_preference_set(await self._prefs.get_all(user_id))
            if profile is None:
                return CandidateFacts(frozenset(), resume_text or "", None), prefs
            parts = [profile.summary or "", *profile.projects, resume_text or ""]
            parts += [f"{e.title} {e.description}" for e in profile.experience]
            return (
                CandidateFacts(
                    skills=frozenset(canonical_skill(k.name) for k in profile.skills),
                    evidence_text="\n".join(parts).lower(),
                    experience_level=profile.experience_level,
                    interests=tuple(profile.career_interests),
                    location=profile.location,
                ),
                prefs,
            )

    async def match_many(self, user_id: uuid.UUID, job_ids: list[uuid.UUID]) -> dict[uuid.UUID, MatchResult]:
        cand, prefs = await self._context(user_id)
        if not job_ids:
            return {}
        async with self._sf() as s:
            jobs = (await s.execute(select(Job).where(Job.id.in_(job_ids)))).scalars().all()
        return {j.id: score_match(cand, prefs, job_facts(j)) for j in jobs}

    async def match_job(self, user_id: uuid.UUID, job: Job) -> MatchOut:
        cand, prefs = await self._context(user_id)
        return to_match_out(job.id, score_match(cand, prefs, job_facts(job)))

    async def recommend(self, user_id: uuid.UUID, page: int, page_size: int) -> RecommendationPage:
        cand, prefs = await self._context(user_id)
        return await self.recommend_facts(cand, prefs, page, page_size)

    async def recommend_facts(
        self, cand: CandidateFacts, prefs: PreferenceSet, page: int, page_size: int
    ) -> RecommendationPage:
        terms = [*(prefs.preferred_roles or cand.interests), *sorted(cand.skills)[:8]]
        query = " ".join(terms) or None
        retrieval: dict[uuid.UUID, float] = {}
        summaries: dict[uuid.UUID, JobSummary] = {}
        for p in range(1, POOL_PAGES + 1):
            res = await self._search.search(
                SearchRequest(query=query, mode="hybrid", page=p, page_size=50, filters=SearchFilters())
            )
            for hit in res.items:
                retrieval.setdefault(hit.job.id, hit.score)
                summaries.setdefault(hit.job.id, hit.job)
            if len(res.items) < 50:
                break

        async with self._sf() as s:
            jobs = (await s.execute(select(Job).where(Job.id.in_(list(retrieval))))).scalars().all()
        scored = []
        for j in jobs:
            r = score_match(cand, prefs, job_facts(j))
            if not r.excluded:
                scored.append((r, j))
        scored.sort(key=lambda x: (-x[0].overall_score, -retrieval[x[1].id], str(x[1].id)))
        window = scored[(page - 1) * page_size : page * page_size]
        return RecommendationPage(
            items=[
                RecommendationItem(
                    job=summaries[j.id], match=to_match_out(j.id, r), retrieval_score=retrieval[j.id]
                )
                for r, j in window
            ],
            total=len(scored), page=page, page_size=page_size,
        )  # fmt: skip
