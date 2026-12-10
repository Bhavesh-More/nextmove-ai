import pytest
from alembic.script import ScriptDirectory
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from alembic import command
from tests.conftest import alembic_config


def test_single_migration_head() -> None:
    heads = ScriptDirectory.from_config(alembic_config()).get_heads()
    assert len(heads) == 1


def test_downgrade_then_upgrade_roundtrip_on_scratch_database() -> None:
    """Runs on a throwaway database so the shared test DB (and its indexed demo data) is untouched."""
    import asyncio

    from sqlalchemy.ext.asyncio import create_async_engine

    from tests.conftest import TEST_DB_URL

    scratch = TEST_DB_URL.rsplit("/", 1)[0] + "/nextmove_migration_scratch"

    async def admin(sql: str) -> None:
        eng = create_async_engine(TEST_DB_URL, isolation_level="AUTOCOMMIT")
        async with eng.connect() as conn:
            await conn.execute(text(sql))
        await eng.dispose()

    asyncio.run(admin("DROP DATABASE IF EXISTS nextmove_migration_scratch"))
    asyncio.run(admin("CREATE DATABASE nextmove_migration_scratch"))
    try:
        cfg = alembic_config()
        cfg.set_main_option("sqlalchemy.url", scratch)
        command.upgrade(cfg, "head")
        command.downgrade(cfg, "base")
        command.upgrade(cfg, "head")
    finally:
        asyncio.run(admin("DROP DATABASE IF EXISTS nextmove_migration_scratch"))


async def test_schema_exists_after_roundtrip(engine: AsyncEngine) -> None:
    async with engine.connect() as conn:
        n = (
            await conn.execute(
                text("SELECT count(*) FROM information_schema.tables WHERE table_name='users'")
            )
        ).scalar_one()
    assert n == 1


@pytest.mark.usefixtures("migrated_db")
def test_models_and_migrations_have_no_drift() -> None:
    command.check(alembic_config())  # raises if autogenerate would emit operations
