import uuid

from sqlalchemy import Boolean, Float, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class CareerPreference(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "career_preferences"
    __table_args__ = (UniqueConstraint("user_id", "key", name="uq_career_pref_user_key"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    key: Mapped[str] = mapped_column(String(50), nullable=False)
    value: Mapped[object] = mapped_column(JSONB, nullable=False)
    explicit: Mapped[bool] = mapped_column(Boolean, nullable=False)
    source: Mapped[str] = mapped_column(String(30), nullable=False)  # ui | agent | resume
    confidence: Mapped[float | None] = mapped_column(Float)
