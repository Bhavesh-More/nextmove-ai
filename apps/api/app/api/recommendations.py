from typing import Annotated

from fastapi import APIRouter, Query, Request

from app.api.deps import CurrentUser
from app.schemas.matching import RecommendationPage
from app.services.recommendations import RecommendationService

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.get("", response_model=RecommendationPage)
async def get_recommendations(
    request: Request,
    user: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=50)] = 10,
) -> RecommendationPage:
    svc: RecommendationService = request.app.state.recommendations
    return await svc.recommend(user.id, page, page_size)
