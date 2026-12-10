import uuid

from sqlalchemy import Boolean, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ResumeDraft(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "resume_drafts"
    __table_args__ = (Index("ix_resume_drafts_resume", "resume_id", "created_at"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
    llm_used: Mapped[bool] = mapped_column(Boolean, nullable=False)
    matched_skills: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, server_default="{}")
    missing_skills: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, server_default="{}")
    unverified_skills: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, server_default="{}")
    rejected_claims: Mapped[list[dict[str, object]]] = mapped_column(JSONB, nullable=False, server_default="[]")
    notes: Mapped[list[str]] = mapped_column(JSONB, nullable=False, server_default="[]")

    changes: Mapped[list["ResumeDraftChange"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="ResumeDraftChange.position"
    )


class ResumeDraftChange(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "resume_draft_changes"

    draft_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("resume_drafts.id", ondelete="CASCADE"), nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    section: Mapped[str] = mapped_column(String(30), nullable=False)
    context: Mapped[str] = mapped_column(String(400), nullable=False, server_default="")
    original_text: Mapped[str] = mapped_column(Text, nullable=False)
    suggested_text: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, server_default="{}")
    decision: Mapped[str] = mapped_column(String(10), nullable=False, server_default="pending")
