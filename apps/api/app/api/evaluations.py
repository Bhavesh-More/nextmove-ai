import uuid
from datetime import datetime
from typing import Any, Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from app.api.deps import CurrentUser
from app.core.errors import AppError
from app.evaluation.runner import EvalConfig
from app.evaluation.service import EvaluationService, NotFoundError, summary_of

router = APIRouter(prefix="/evaluations", tags=["evaluations"])

Method = Literal["keyword", "vector", "hybrid", "recommender"]


class RunIn(BaseModel):
    methods: list[Method] = Field(
        default_factory=lambda: ["keyword", "vector", "hybrid", "recommender"],  # type: ignore[arg-type]
        min_length=1,
    )
    ks: list[int] = Field(default_factory=lambda: [5, 10], min_length=1, max_length=5)
    include_fairness: bool = True
    include_agent: bool = False


class RunBrief(BaseModel):
    id: uuid.UUID
    status: str
    created_at: datetime
    finished_at: datetime | None
    dataset_version: str
    summary: dict[str, dict[str, float]] = {}


class ResultRow(BaseModel):
    category: str
    method: str | None
    metric: str
    value: float | None


class RunDetail(RunBrief):
    config: dict[str, Any]
    report: dict[str, Any] | None
    error: str | None
    results: list[ResultRow]


class RunList(BaseModel):
    items: list[RunBrief]


def _svc(request: Request) -> EvaluationService:
    svc: EvaluationService = request.app.state.evaluation_service
    return svc


def _brief(run: Any) -> RunBrief:
    return RunBrief(
        id=run.id, status=run.status, created_at=run.created_at, finished_at=run.finished_at,
        dataset_version=run.dataset_version, summary=summary_of(run),
    )  # fmt: skip


@router.post("/run", response_model=RunBrief, status_code=202)
async def start_run(request: Request, body: RunIn, user: CurrentUser) -> RunBrief:
    if any(k < 1 or k > 50 for k in body.ks):
        raise AppError(422, "validation_error", "ks must be between 1 and 50")
    run = await _svc(request).create_run(
        user.id, EvalConfig(methods=list(body.methods), ks=body.ks, include_fairness=body.include_fairness,
                            include_agent=body.include_agent),
    )  # fmt: skip
    return RunBrief(id=run.id, status=run.status, created_at=run.created_at, finished_at=None,
                    dataset_version=run.dataset_version)  # fmt: skip


@router.get("", response_model=RunList)
async def list_runs(request: Request, user: CurrentUser) -> RunList:
    return RunList(items=[_brief(r) for r in await _svc(request).list(user.id)])


@router.get("/{run_id}", response_model=RunDetail)
async def get_run(request: Request, run_id: uuid.UUID, user: CurrentUser) -> RunDetail:
    try:
        run = await _svc(request).get(user.id, run_id)
    except NotFoundError as exc:
        raise AppError(404, "not_found", "Evaluation run not found") from exc
    return RunDetail(
        **_brief(run).model_dump(), config=run.config, report=run.report, error=run.error,
        results=[ResultRow(category=r.category, method=r.method, metric=r.metric, value=r.value) for r in run.results],
    )  # fmt: skip
