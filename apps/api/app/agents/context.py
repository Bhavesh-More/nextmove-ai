import uuid
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.retrieval.search import SearchService
from app.services.preferences import PreferenceService
from app.services.recommendations import RecommendationService
from app.services.saved_jobs import SavedJobService
from app.tailoring.service import TailoringService


@dataclass
class Services:
    session_factory: async_sessionmaker[AsyncSession]
    search: SearchService
    recommendations: RecommendationService
    prefs: PreferenceService
    saved: SavedJobService
    tailoring: TailoringService


@dataclass(frozen=True)
class ToolContext:
    """user_id comes from the authenticated request, never from model output."""

    user_id: uuid.UUID
    services: Services
