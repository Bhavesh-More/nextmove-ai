import asyncio
import logging
import uuid
from collections.abc import Sequence

from sqlalchemy import or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.models import Job, JobEmbedding
from app.retrieval.embeddings import Embedder, embedding_stamp, job_embedding_text

logger = logging.getLogger("nextmove.indexer")


class JobIndexer:
    """Embeds active jobs whose content changed since their stored embedding (or that have none)."""

    def __init__(
        self, session_factory: async_sessionmaker[AsyncSession], embedder: Embedder, batch_size: int = 64
    ) -> None:
        self._sf = session_factory
        self._embedder = embedder
        self._batch = batch_size

    async def index_pending(self, job_ids: Sequence[uuid.UUID] | None = None) -> int:
        """Embed stale/missing active jobs; `job_ids` limits scope (e.g. an ingestion run's changes)."""
        total = 0
        while True:
            async with self._sf() as session:
                stmt = (
                    select(Job)
                    .outerjoin(JobEmbedding, JobEmbedding.job_id == Job.id)
                    .where(
                        Job.status == "active",
                        or_(
                            JobEmbedding.job_id.is_(None),
                            JobEmbedding.content_hash != Job.content_hash,
                            JobEmbedding.model != embedding_stamp(self._embedder.model_name),
                        ),
                    )
                    .order_by(Job.created_at)
                    .limit(self._batch)
                )
                if job_ids is not None:
                    stmt = stmt.where(Job.id.in_(list(job_ids)))
                jobs = (await session.execute(stmt)).scalars().all()
                if not jobs:
                    return total
                vectors = await asyncio.to_thread(self._embedder.embed, [job_embedding_text(j) for j in jobs])
                for job, vec in zip(jobs, vectors, strict=True):
                    ins = insert(JobEmbedding).values(
                        job_id=job.id, embedding=vec, content_hash=job.content_hash,
                        model=embedding_stamp(self._embedder.model_name),
                    )  # fmt: skip
                    await session.execute(
                        ins.on_conflict_do_update(
                            index_elements=["job_id"],
                            set_={
                                "embedding": ins.excluded.embedding,
                                "content_hash": ins.excluded.content_hash,
                                "model": ins.excluded.model,
                            },
                        )
                    )
                await session.commit()
                total += len(jobs)
                logger.info("embedded %d jobs", len(jobs))
