from fastapi import APIRouter

from app.api.deps import CurrentUser, SessionDep
from app.schemas.profile import ProfileIn, ProfileOut
from app.services.profile_service import get_or_create_profile, replace_profile

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("", response_model=ProfileOut)
async def read_profile(user: CurrentUser, session: SessionDep) -> ProfileOut:
    profile = await get_or_create_profile(session, user.id)
    return ProfileOut.model_validate(profile)


@router.put("", response_model=ProfileOut)
async def update_profile(body: ProfileIn, user: CurrentUser, session: SessionDep) -> ProfileOut:
    profile = await replace_profile(session, user.id, body)
    return ProfileOut.model_validate(profile)
