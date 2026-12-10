import logging
import uuid
from datetime import UTC, datetime
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.evaluation.dataset import load_benchmark
from app.evaluation.runner import EvalConfig, EvaluationRunner, RunReport
from app.models import EvaluationResult, EvaluationRun

logger = logging.getLogger("nextmove.evaluation")


class EvaluationQueue(Protocol):
    def enqueue_evaluation(self, run_id: str) -> None: ...


class NotFoundError(LookupError):
    pass


def flatten(report: RunReport) -> list[tuple[str, str | None, str, float | None]]:
    """Scalar view of a report for querying/comparison: (category, method, metric, value)."""
    rows: list[tuple[str, str | None, str, float | None]] = []
    for method, metrics in report.retrieval.items():
        rows += [("retrieval", method, n, float(v)) for n, v in metrics.items()]
    for method, lat in report.latency_ms.items():
        rows += [("latency_ms", method, n, float(v)) for n, v in lat.items()]
    for cat, section in (
        ("explanation", report.explanation), ("fairness", report.fairness), ("memory", report.memory),
        ("tool_layer", report.tool_layer), ("agent", report.agent), ("system", report.system),
    ):  # fmt: skip
        for name, v in section.items():
            if isinstance(v, bool):
                rows.append((cat, None, name, float(v)))
            elif isinstance(v, (int, float)):
                rows.append((cat, None, name, float(v)))
    return rows


class EvaluationService:
    def __init__(
        self, session_factory: async_sessionmaker[AsyncSession], runner: EvaluationRunner, queue: EvaluationQueue
    ) -> None:
        self._sf = session_factory
        self._runner = runner
        self._queue = queue

    async def create_run(self, user_id: uuid.UUID, cfg: EvalConfig) -> EvaluationRun:
        for m in cfg.methods:
            if m not in ("keyword", "vector", "hybrid", "recommender"):
                raise ValueError(f"Unknown method: {m}")
        async with self._sf() as s:
            run = EvaluationRun(
                user_id=user_id, status="queued", dataset_version=load_benchmark().version,
                config={"methods": cfg.methods, "ks": cfg.ks, "include_fairness": cfg.include_fairness,
                        "include_agent": cfg.include_agent},
            )  # fmt: skip
            s.add(run)
            await s.commit()
            run_id = run.id
        self._queue.enqueue_evaluation(str(run_id))
        return run

    async def execute(self, run_id: uuid.UUID) -> None:
        async with self._sf() as s:
            run = await s.get(EvaluationRun, run_id)
            if run is None or run.status in ("completed", "failed", "running"):
                return  # duplicate delivery / already handled
            run.status = "running"
            run.started_at = datetime.now(UTC)
            cfg = EvalConfig(**run.config)
            await s.commit()
        try:
            report = await self._runner.run(cfg)
        except Exception as exc:
            logger.exception("evaluation run %s failed", run_id)
            await self._finish(run_id, "failed", None, f"Evaluation failed ({type(exc).__name__})")
            return
        await self._finish(run_id, "completed", report, None)

    async def _finish(self, run_id: uuid.UUID, status: str, report: RunReport | None, error: str | None) -> None:
        async with self._sf() as s:
            run = await s.get(EvaluationRun, run_id)
            assert run is not None
            run.status = status
            run.error = error
            run.finished_at = datetime.now(UTC)
            if report is not None:
                run.report = report.to_dict()
                run.results = [
                    EvaluationResult(category=c, method=m, metric=n, value=v) for c, m, n, v in flatten(report)
                ]
            await s.commit()

    async def get(self, user_id: uuid.UUID, run_id: uuid.UUID) -> EvaluationRun:
        async with self._sf() as s:
            run = (
                await s.execute(
                    select(EvaluationRun).where(EvaluationRun.id == run_id, EvaluationRun.user_id == user_id)
                )
            ).scalar_one_or_none()
            if run is None:
                raise NotFoundError(str(run_id))
            return run

    async def list(self, user_id: uuid.UUID) -> list[EvaluationRun]:
        async with self._sf() as s:
            rows = await s.execute(
                select(EvaluationRun).where(EvaluationRun.user_id == user_id).order_by(EvaluationRun.created_at.desc())
            )
            return list(rows.scalars())


def summary_of(run: EvaluationRun) -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    for r in run.results:
        if (
            r.category == "retrieval"
            and r.method
            and r.value is not None
            and (r.metric.startswith(("ndcg", "precision")) or r.metric == "mrr")
        ):
            out.setdefault(r.method, {})[r.metric] = r.value
    return out
