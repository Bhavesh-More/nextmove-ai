from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine


async def test_database_connection(engine: AsyncEngine) -> None:
    async with engine.connect() as conn:
        assert (await conn.execute(text("SELECT 1"))).scalar_one() == 1


async def test_pgvector_extension_enabled_by_migration(engine: AsyncEngine) -> None:
    async with engine.connect() as conn:
        row = (
            await conn.execute(text("SELECT extname FROM pg_extension WHERE extname='vector'"))
        ).scalar_one_or_none()
    assert row == "vector"


async def test_pgvector_cosine_distance_works(engine: AsyncEngine) -> None:
    async with engine.connect() as conn:
        dist = (await conn.execute(text("SELECT '[1,0,0]'::vector <=> '[0,1,0]'::vector"))).scalar_one()
    assert abs(dist - 1.0) < 1e-6  # orthogonal vectors -> cosine distance 1


async def test_users_table_created_by_migration(engine: AsyncEngine) -> None:
    async with engine.connect() as conn:
        cols = (
            (
                await conn.execute(
                    text("SELECT column_name FROM information_schema.columns WHERE table_name='users'")
                )
            )
            .scalars()
            .all()
        )
    assert {"id", "email", "display_name", "created_at", "updated_at"} <= set(cols)
