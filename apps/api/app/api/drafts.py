import uuid
from typing import Annotated, Literal

from fastapi import APIRouter, Query, Request, Response

from app.api.deps import CurrentUser
from app.core.errors import AppError
from app.tailoring.schemas import DecisionIn, DraftList, DraftOut, TailorIn
from app.tailoring.service import NotFoundError, ResumeNotReadyError, TailoringService

router = APIRouter(tags=["tailoring"])


def _svc(request: Request) -> TailoringService:
    svc: TailoringService = request.app.state.tailoring
    return svc


@router.post("/resumes/{resume_id}/tailor", response_model=DraftOut, status_code=201)
async def tailor_resume(request: Request, resume_id: uuid.UUID, body: TailorIn, user: CurrentUser) -> DraftOut:
    try:
        return await _svc(request).create_draft(user.id, resume_id, body.job_id)
    except NotFoundError as exc:
        raise AppError(404, "not_found", f"{exc} not found") from exc
    except ResumeNotReadyError as exc:
        raise AppError(409, "resume_not_ready", "Resume is still being processed or failed to parse") from exc


@router.get("/resumes/{resume_id}/drafts", response_model=DraftList)
async def list_drafts(request: Request, resume_id: uuid.UUID, user: CurrentUser) -> DraftList:
    return DraftList(items=await _svc(request).list_drafts(user.id, resume_id))


@router.get("/drafts/{draft_id}", response_model=DraftOut)
async def get_draft(request: Request, draft_id: uuid.UUID, user: CurrentUser) -> DraftOut:
    try:
        return await _svc(request).get_draft(user.id, draft_id)
    except NotFoundError as exc:
        raise AppError(404, "not_found", "Draft not found") from exc


@router.patch("/drafts/{draft_id}/changes/{change_id}")
async def decide_change(
    request: Request, draft_id: uuid.UUID, change_id: uuid.UUID, body: DecisionIn, user: CurrentUser
) -> dict[str, str]:
    try:
        decision = await _svc(request).decide(user.id, draft_id, change_id, body.decision)
    except NotFoundError as exc:
        raise AppError(404, "not_found", "Change not found") from exc
    return {"id": str(change_id), "decision": decision}


@router.get("/drafts/{draft_id}/export")
async def export_draft(
    request: Request,
    draft_id: uuid.UUID,
    user: CurrentUser,
    format: Annotated[Literal["md", "txt"], Query()] = "txt",
) -> Response:
    try:
        text, unapplied = await _svc(request).export(user.id, draft_id, format)
    except NotFoundError as exc:
        raise AppError(404, "not_found", "Draft not found") from exc
    media = "text/markdown" if format == "md" else "text/plain"
    return Response(
        content=text,
        media_type=f"{media}; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="tailored-resume.{format}"',
            "X-Unapplied-Changes": str(unapplied),
        },
    )
