import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Request
from sqlalchemy import select

from app.api.deps import CurrentUser, SessionDep
from app.core.errors import AppError
from app.models import Job
from app.retrieval.search import SearchService
from app.schemas.jobs import (
    EmploymentType,
    JobDetail,
    JobListItem,
    JobListResponse,
    SearchFilters,
    SearchMode,
    SearchPage,
    SearchRequest,
    SortOrder,
    WorkMode,
)
from app.schemas.matching import MatchOut
from app.services.recommendations import RecommendationService
from app.tailoring.fit import ResumeFit
from app.tailoring.fit_service import FitService
from app.tailoring.service import NotFoundError, ResumeNotReadyError

router = APIRouter(prefix="/jobs", tags=["jobs"])


async def _run(request: Request, req: SearchRequest, user_id: uuid.UUID) -> JobListResponse:
    service: SearchService = request.app.state.search
    if req.rerank and service.reranker is None:
        raise AppError(422, "rerank_unavailable", "Reranking is not enabled on this server")
    page: SearchPage = await service.search(req)
    recs: RecommendationService = request.app.state.recommendations
    matches = await recs.match_many(user_id, [h.job.id for h in page.items])
    return JobListResponse(
        items=[
            JobListItem(
                **h.job.model_dump(), score=h.score, keyword_rank=h.keyword_rank, vector_rank=h.vector_rank,
                match_score=matches[h.job.id].overall_score if h.job.id in matches else None,
                excluded=matches[h.job.id].excluded if h.job.id in matches else False,
            )
            for h in page.items
        ],
        total=page.total, page=page.page, page_size=page.page_size, mode=page.mode,
        latency_ms=page.latency_ms,
    )  # fmt: skip


@router.get("", response_model=JobListResponse)
async def list_jobs(
    request: Request,
    user: CurrentUser,
    q: Annotated[str | None, Query(max_length=500)] = None,
    mode: SearchMode = "hybrid",
    sort: SortOrder = "relevance",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 10,
    role: Annotated[str | None, Query(max_length=100)] = None,
    location: Annotated[str | None, Query(max_length=100)] = None,
    employment_type: Annotated[list[EmploymentType] | None, Query()] = None,
    work_mode: Annotated[list[WorkMode] | None, Query()] = None,
    experience_years: Annotated[int | None, Query(ge=0, le=60)] = None,
    salary_min: Annotated[int | None, Query(ge=0)] = None,
    skills: Annotated[list[str] | None, Query(max_length=20)] = None,
    posted_within_days: Annotated[int | None, Query(ge=1, le=3650)] = None,
    demo: bool | None = None,
    rerank: bool = False,
) -> JobListResponse:
    req = SearchRequest(
        query=q, mode=mode, sort=sort, page=page, page_size=page_size, rerank=rerank,
        filters=SearchFilters(
            role=role, location=location, employment_type=employment_type or [],
            work_mode=work_mode or [], experience_years=experience_years, salary_min=salary_min,
            skills=skills or [], posted_within_days=posted_within_days, demo=demo,
        ),
    )  # fmt: skip
    return await _run(request, req, user.id)


@router.post("/search", response_model=JobListResponse)
async def search_jobs(request: Request, body: SearchRequest, user: CurrentUser) -> JobListResponse:
    return await _run(request, body, user.id)


async def _job_or_404(session: SessionDep, job_id: uuid.UUID) -> Job:
    job = (await session.execute(select(Job).where(Job.id == job_id))).scalar_one_or_none()
    if job is None:
        raise AppError(404, "not_found", "Job not found")
    return job


@router.get("/{job_id}/resume-fit", response_model=ResumeFit)
async def get_resume_fit(
    request: Request, job_id: uuid.UUID, user: CurrentUser, resume_id: uuid.UUID | None = None
) -> ResumeFit:
    svc: FitService = request.app.state.fit
    try:
        return await svc.analyze(user.id, job_id, resume_id)
    except NotFoundError as exc:
        raise AppError(404, "not_found", f"{exc} not found") from exc
    except ResumeNotReadyError as exc:
        raise AppError(409, "resume_not_ready", "Resume is still being processed or failed to parse") from exc


@router.get("/{job_id}/match", response_model=MatchOut)
async def get_job_match(request: Request, job_id: uuid.UUID, user: CurrentUser, session: SessionDep) -> MatchOut:
    job = await _job_or_404(session, job_id)
    svc: RecommendationService = request.app.state.recommendations
    return await svc.match_job(user.id, job)


@router.get("/{job_id}", response_model=JobDetail)
async def get_job(job_id: uuid.UUID, _user: CurrentUser, session: SessionDep) -> JobDetail:
    job = (await session.execute(select(Job).where(Job.id == job_id))).scalar_one_or_none()
    if job is None:
        raise AppError(404, "not_found", "Job not found")
    return JobDetail.from_job(job)
