import uuid
from typing import Annotated

from fastapi import APIRouter, File, Request, UploadFile
from sqlalchemy import select

from app.api.deps import CurrentUser, SessionDep
from app.core.errors import AppError
from app.models import Resume
from app.schemas.profile import ResumeList, ResumeOut

router = APIRouter(prefix="/resumes", tags=["resumes"])


def _out(r: Resume) -> ResumeOut:
    return ResumeOut(
        id=r.id,
        filename=r.filename,
        status=r.status,
        error=r.error,
        size_bytes=r.size_bytes,
        fact_count=len(r.facts),
        created_at=r.created_at,
    )


@router.post("", response_model=ResumeOut, status_code=202)
async def upload_resume(
    request: Request, user: CurrentUser, session: SessionDep, file: Annotated[UploadFile, File()]
) -> ResumeOut:
    settings = request.app.state.settings
    limit = settings.max_resume_size_mb * 1024 * 1024
    name = (file.filename or "").strip()
    if not name.lower().endswith(".pdf") or file.content_type != "application/pdf":
        raise AppError(415, "unsupported_media_type", "Only PDF resumes are accepted")
    data = await file.read(limit + 1)
    if len(data) > limit:
        raise AppError(413, "payload_too_large", f"Resume exceeds {settings.max_resume_size_mb} MB")
    if not data:
        raise AppError(422, "empty_file", "Uploaded file is empty")
    if not data.startswith(b"%PDF-"):
        raise AppError(415, "unsupported_media_type", "File content is not a PDF")

    key = await request.app.state.storage.save(user.id, data)
    resume = Resume(
        user_id=user.id,
        filename=name[-255:],
        content_type="application/pdf",
        size_bytes=len(data),
        storage_key=key,
        status="pending",
    )
    session.add(resume)
    await session.flush()
    await session.refresh(resume)
    out = _out(resume)
    await session.commit()  # job must see the row before it is enqueued
    request.app.state.resume_queue.enqueue_resume_parse(str(resume.id))
    return out


@router.get("", response_model=ResumeList)
async def list_resumes(user: CurrentUser, session: SessionDep) -> ResumeList:
    rows = (
        (
            await session.execute(
                select(Resume).where(Resume.user_id == user.id).order_by(Resume.created_at.desc())
            )
        )
        .scalars()
        .all()
    )
    return ResumeList(items=[_out(r) for r in rows])


@router.get("/{resume_id}", response_model=ResumeOut)
async def get_resume(resume_id: uuid.UUID, user: CurrentUser, session: SessionDep) -> ResumeOut:
    resume = (
        await session.execute(select(Resume).where(Resume.id == resume_id, Resume.user_id == user.id))
    ).scalar_one_or_none()
    if resume is None:
        raise AppError(404, "not_found", "Resume not found")
    return _out(resume)
