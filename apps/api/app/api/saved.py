import uuid
from datetime import datetime

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from app.api.deps import CurrentUser
from app.core.errors import AppError
from app.schemas.jobs import JobSummary
from app.schemas.matching import MatchOut
from app.services.recommendations import RecommendationService
from app.services.saved_jobs import JobNotFoundError, SavedJobService, SavedStatus

router = APIRouter(tags=["saved-jobs"])


class SavedOut(BaseModel):
    job_id: uuid.UUID
    status: str
    saved_at: datetime


class SavedItem(SavedOut):
    job: JobSummary
    match: MatchOut


class SavedList(BaseModel):
    items: list[SavedItem]


class StatusIn(BaseModel):
    status: SavedStatus


@router.post("/jobs/{job_id}/save", response_model=SavedOut, status_code=201)
async def save_job(request: Request, response: Response, job_id: uuid.UUID, user: CurrentUser) -> SavedOut:
    svc: SavedJobService = request.app.state.saved_jobs
    try:
        row, created = await svc.save(user.id, job_id)
    except JobNotFoundError as exc:
        raise AppError(404, "not_found", "Job not found") from exc
    if not created:
        response.status_code = 200
    return SavedOut(job_id=row.job_id, status=row.status, saved_at=row.created_at)


@router.get("/saved-jobs", response_model=SavedList)
async def list_saved(request: Request, user: CurrentUser) -> SavedList:
    svc: SavedJobService = request.app.state.saved_jobs
    recs: RecommendationService = request.app.state.recommendations
    items = []
    for row, job in await svc.list(user.id):
        items.append(
            SavedItem(
                job_id=row.job_id, status=row.status, saved_at=row.created_at,
                job=JobSummary.from_job(job), match=await recs.match_job(user.id, job),
            )
        )  # fmt: skip
    return SavedList(items=items)


@router.patch("/saved-jobs/{job_id}", response_model=SavedOut)
async def update_saved(request: Request, job_id: uuid.UUID, body: StatusIn, user: CurrentUser) -> SavedOut:
    svc: SavedJobService = request.app.state.saved_jobs
    row = await svc.set_status(user.id, job_id, body.status)
    if row is None:
        raise AppError(404, "not_found", "Saved job not found")
    return SavedOut(job_id=row.job_id, status=row.status, saved_at=row.created_at)


@router.delete("/saved-jobs/{job_id}", status_code=204)
async def delete_saved(request: Request, job_id: uuid.UUID, user: CurrentUser) -> Response:
    svc: SavedJobService = request.app.state.saved_jobs
    if not await svc.remove(user.id, job_id):
        raise AppError(404, "not_found", "Saved job not found")
    return Response(status_code=204)
