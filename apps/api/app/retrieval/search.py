"""Hybrid job search: SQL hard filters + Postgres full-text + pgvector, fused with RRF."""

import asyncio
import logging
import time
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, cast

from sqlalchemy import ColumnElement, Text, and_, func, or_, select
from sqlalchemy import cast as sa_cast
from sqlalchemy.dialects.postgresql import ARRAY, TSQUERY
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.types import String

from app.ingestion.normalize import normalize_location
from app.ingestion.skills_vocab import canonical_skill
from app.models import Job, JobEmbedding
from app.retrieval.embeddings import Embedder
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.rerank import Reranker
from app.schemas.jobs import JobSummary, SearchFilters, SearchHit, SearchPage, SearchRequest

__all__ = ["SearchFilters", "SearchRequest", "SearchService"]

logger = logging.getLogger("nextmove.search")

POOL_SIZE = 100  # candidates taken from each retriever before fusion
# No absolute similarity floor: paraphrase queries legitimately score ~0.14 against long listings while
# nonsense scores ~0.17 with MiniLM, so any absolute cutoff either empties real searches or lets junk in.
# Instead keep matches within a fraction of the best one (trims the tail, never empties a search).
VECTOR_RELATIVE_CUTOFF = 0.5
# Measured on the benchmark (110 jobs): keyword weight 0 -> nDCG@10 0.935, 0.25 -> 0.922, 0.5 -> 0.905, 1.0 -> 0.871.
# Labels are role-family level, which vectors capture; keywords matter for exact tokens (names, rare terms), so
# keep 0.5 rather than 0 and accept a small benchmark cost.
FUSION_WEIGHTS = {"keyword": 0.5, "vector": 1.0}


def _freshness() -> ColumnElement[datetime]:
    return func.coalesce(Job.posted_at, Job.first_seen_at)


def build_conditions(f: SearchFilters, now: datetime) -> list[ColumnElement[bool]]:
    conds: list[ColumnElement[bool]] = [Job.status == "active"]
    if f.role:
        conds.append(Job.title.ilike(f"%{f.role.strip()}%"))
    if f.location:
        loc = normalize_location(f.location)
        parts = []
        if loc.city:
            parts.append(func.lower(Job.city) == loc.city.lower())
        if loc.country:
            parts.append(func.lower(Job.country) == loc.country.lower())
        if parts:
            conds.append(and_(*parts) if len(parts) > 1 else parts[0])
    if f.employment_type:
        conds.append(Job.employment_type.in_(f.employment_type))
    if f.work_mode:
        conds.append(Job.work_mode.in_(f.work_mode))
    if f.experience_years is not None:
        conds.append(or_(Job.experience_min_years.is_(None), Job.experience_min_years <= f.experience_years))
    if f.salary_min is not None:
        # Unknown salary can't be verified against the constraint, so it is kept; known-low is excluded.
        top = func.coalesce(Job.salary_max, Job.salary_min)
        conds.append(or_(top.is_(None), top >= f.salary_min))
    if f.skills:
        wanted = sorted({canonical_skill(s) for s in f.skills})
        have = func.array_cat(Job.required_skills, Job.preferred_skills, type_=ARRAY(String))
        conds.append(have.contains(wanted))
    if f.demo is not None:
        conds.append(Job.is_demo.is_(f.demo))
    if f.posted_within_days is not None:
        conds.append(_freshness() >= now - timedelta(days=f.posted_within_days))
    return conds


def _keyword_tsquery(q: str) -> ColumnElement[Any]:
    # plainto_tsquery ANDs lexemes; OR-ing them gives recall, ts_rank_cd then orders by coverage.
    return sa_cast(func.replace(sa_cast(func.plainto_tsquery("english", q), Text), "&", "|"), TSQUERY)


class SearchService:
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        embedder: Embedder,
        reranker: Reranker | None = None,
    ) -> None:
        self._sf = session_factory
        self._embedder = embedder
        self.reranker = reranker

    async def search(self, req: SearchRequest, now: datetime | None = None) -> SearchPage:
        if req.rerank and self.reranker is None:
            raise ValueError("reranker is not configured")
        now = now or datetime.now(UTC)
        started = time.perf_counter()
        timings: dict[str, float] = {}
        conds = build_conditions(req.filters, now)

        async with self._sf() as session:
            if req.query is None:
                page = await self._browse(session, req, conds, timings)
            else:
                page = await self._ranked(session, req, conds, timings)

        elapsed = (time.perf_counter() - started) * 1000
        page.latency_ms = round(max(elapsed, 0.001), 3)
        page.timings_ms = timings
        logger.info(
            "search mode=%s q_len=%d total=%d latency_ms=%.1f",
            req.mode, len(req.query or ""), page.total, elapsed,
        )  # fmt: skip
        return page

    # -- no query: filters only, newest first -------------------------------------------------
    async def _browse(
        self, session: AsyncSession, req: SearchRequest, conds: list[Any], timings: dict[str, float]
    ) -> SearchPage:
        t = time.perf_counter()
        total = (await session.execute(select(func.count()).select_from(Job).where(*conds))).scalar_one()
        jobs = (
            await session.execute(
                select(Job).where(*conds).order_by(_freshness().desc(), Job.id)
                .offset((req.page - 1) * req.page_size).limit(req.page_size)
            )
        ).scalars().all()  # fmt: skip
        timings["filter"] = round((time.perf_counter() - t) * 1000, 3)
        hits = [SearchHit(job=JobSummary.from_job(j), score=0.0) for j in jobs]
        return SearchPage(items=hits, total=total, page=req.page, page_size=req.page_size,
                          mode="browse", latency_ms=0, timings_ms={})  # fmt: skip

    # -- query: keyword / vector / hybrid -----------------------------------------------------
    async def _ranked(
        self, session: AsyncSession, req: SearchRequest, conds: list[Any], timings: dict[str, float]
    ) -> SearchPage:
        assert req.query is not None
        keyword_ids: list[uuid.UUID] = []
        vector_ids: list[uuid.UUID] = []
        similarity: dict[uuid.UUID, float] = {}

        if req.mode in ("keyword", "hybrid"):
            t = time.perf_counter()
            tsq = _keyword_tsquery(req.query)
            rows = await session.execute(
                select(Job.id)
                .where(*conds, Job.search_tsv.op("@@")(tsq))
                .order_by(func.ts_rank_cd(Job.search_tsv, tsq).desc(), Job.id)
                .limit(POOL_SIZE)
            )
            keyword_ids = list(rows.scalars())
            timings["keyword"] = round((time.perf_counter() - t) * 1000, 3)

        if req.mode in ("vector", "hybrid"):
            t = time.perf_counter()
            qvec = (await asyncio.to_thread(self._embedder.embed, [req.query]))[0]
            dist = JobEmbedding.embedding.cosine_distance(qvec)
            rows = await session.execute(
                select(Job.id, dist.label("dist"))
                .join(JobEmbedding, JobEmbedding.job_id == Job.id)
                .where(*conds)
                .order_by(dist, Job.id)
                .limit(POOL_SIZE)
            )
            scored = [(jid, 1.0 - float(d)) for jid, d in cast(list[tuple[uuid.UUID, float]], rows.all())]
            best = scored[0][1] if scored else 0.0
            for jid, sim in scored:
                if sim > 0 and sim >= VECTOR_RELATIVE_CUTOFF * best:
                    vector_ids.append(jid)
                    similarity[jid] = sim
            timings["vector"] = round((time.perf_counter() - t) * 1000, 3)

        t = time.perf_counter()
        rankings = {}
        if req.mode in ("keyword", "hybrid"):
            rankings["keyword"] = keyword_ids
        if req.mode in ("vector", "hybrid"):
            rankings["vector"] = vector_ids
        fused = reciprocal_rank_fusion(rankings, weights=FUSION_WEIGHTS)
        timings["fusion"] = round((time.perf_counter() - t) * 1000, 3)
        kw_rank = {j: i for i, j in enumerate(keyword_ids, 1)}
        vec_rank = {j: i for i, j in enumerate(vector_ids, 1)}

        if req.rerank and fused:
            assert self.reranker is not None
            t = time.perf_counter()
            head = fused[: req.rerank_top_n]
            jobs = await self._load(session, [j for j, _ in head])
            docs = [f"{jobs[j].title}. {jobs[j].description[:1000]}" for j, _ in head]
            scores = await asyncio.to_thread(self.reranker.rerank, req.query, docs)
            reordered = sorted(zip(head, scores, strict=True), key=lambda x: -x[1])
            fused = [(j, s) for (j, _), s in reordered] + fused[req.rerank_top_n :]
            timings["rerank"] = round((time.perf_counter() - t) * 1000, 3)

        if req.sort == "newest":
            all_jobs = await self._load(session, [j for j, _ in fused])
            fused.sort(key=lambda x: all_jobs[x[0]].posted_at or all_jobs[x[0]].first_seen_at, reverse=True)

        total = len(fused)
        start = (req.page - 1) * req.page_size
        window = fused[start : start + req.page_size]
        jobs = await self._load(session, [j for j, _ in window])
        hits = [
            SearchHit(
                job=JobSummary.from_job(jobs[j]), score=score,
                keyword_rank=kw_rank.get(j), vector_rank=vec_rank.get(j),
                vector_similarity=similarity.get(j),
            )
            for j, score in window
        ]  # fmt: skip
        return SearchPage(items=hits, total=total, page=req.page, page_size=req.page_size,
                          mode=req.mode, latency_ms=0, timings_ms={})  # fmt: skip

    @staticmethod
    async def _load(session: AsyncSession, ids: list[uuid.UUID]) -> dict[uuid.UUID, Job]:
        if not ids:
            return {}
        rows = (await session.execute(select(Job).where(Job.id.in_(ids)))).scalars().all()
        return {j.id: j for j in rows}
