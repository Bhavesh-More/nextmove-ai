import pytest
from alembic.script import ScriptDirectory
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from alembic import command
from tests.conftest import alembic_config


def test_single_migration_head() -> None:
    heads = ScriptDirectory.from_config(alembic_config()).get_heads()
    assert len(heads) == 1


@pytest.mark.usefixtures("migrated_db")
def test_downgrade_then_upgrade_roundtrip() -> None:
    cfg = alembic_config()
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")


async def test_schema_exists_after_roundtrip(engine: AsyncEngine) -> None:
    async with engine.connect() as conn:
        n = (
            await conn.execute(
                text("SELECT count(*) FROM information_schema.tables WHERE table_name='users'")
            )
        ).scalar_one()
    assert n == 1
