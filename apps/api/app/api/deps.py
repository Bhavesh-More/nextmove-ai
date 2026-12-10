import re
from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends, Header, Request
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.models import User

_EMAIL = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,255}$")


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


SessionDep = Annotated[AsyncSession, Depends(get_session)]


async def get_current_user(
    request: Request,
    session: SessionDep,
    x_demo_user: Annotated[str | None, Header()] = None,
) -> User:
    """Development-only demo identity via X-Demo-User. Replace with a real auth provider later."""
    settings = request.app.state.settings
    if not settings.demo_auth_enabled or not x_demo_user or not _EMAIL.match(x_demo_user):
        raise AppError(401, "unauthorized", "Authentication required")
    email = x_demo_user.lower()
    await session.execute(
        insert(User)
        .values(email=email, display_name=email.split("@")[0])
        .on_conflict_do_nothing(index_elements=["email"])
    )
    user = (await session.execute(select(User).where(User.email == email))).scalar_one()
    await session.commit()  # other sessions (agent tools, services) must be able to see the user row
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
