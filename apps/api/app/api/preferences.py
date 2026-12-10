from typing import Any

from fastapi import APIRouter, Request

from app.api.deps import CurrentUser
from app.core.errors import AppError
from app.schemas.matching import (
    PreferenceOut,
    PreferenceResult,
    PreferencesPut,
    PreferencesPutResponse,
    PreferencesResponse,
)
from app.services.preferences import PreferenceError, PreferenceService

router = APIRouter(prefix="/preferences", tags=["preferences"])


def _items(prefs: dict[str, Any]) -> list[PreferenceOut]:
    return [
        PreferenceOut(
            key=p.key, value=p.value, explicit=p.explicit, source=p.source,
            confidence=p.confidence, created_at=p.created_at, updated_at=p.updated_at,
        )
        for _, p in sorted(prefs.items())
    ]  # fmt: skip


@router.get("", response_model=PreferencesResponse)
async def get_preferences(request: Request, user: CurrentUser) -> PreferencesResponse:
    svc: PreferenceService = request.app.state.preferences
    return PreferencesResponse(items=_items(await svc.get_all(user.id)))


@router.put("", response_model=PreferencesPutResponse)
async def put_preferences(request: Request, body: PreferencesPut, user: CurrentUser) -> PreferencesPutResponse:
    svc: PreferenceService = request.app.state.preferences
    results: list[PreferenceResult] = []
    for item in body.preferences:
        try:
            res = await svc.apply(
                user.id, item.key, item.value, explicit=item.explicit, source=item.source,
                confidence=item.confidence,
            )  # fmt: skip
        except PreferenceError as exc:
            raise AppError(422, "invalid_preference", str(exc)) from exc
        results.append(PreferenceResult(key=item.key, applied=res.applied, reason=res.reason))
    return PreferencesPutResponse(results=results, items=_items(await svc.get_all(user.id)))
