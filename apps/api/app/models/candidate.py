import uuid

from sqlalchemy import ForeignKey, Index, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class CandidateProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "candidate_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    headline: Mapped[str | None] = mapped_column(String(300))
    summary: Mapped[str | None] = mapped_column(Text)
    location: Mapped[str | None] = mapped_column(String(200))
    experience_level: Mapped[str | None] = mapped_column(String(20))
    career_interests: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, server_default="{}")
    certifications: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, server_default="{}")
    projects: Mapped[list[str]] = mapped_column(ARRAY(String), nullable=False, server_default="{}")

    skills: Mapped[list["CandidateSkill"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="CandidateSkill.name"
    )
    experience: Mapped[list["CandidateExperience"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="CandidateExperience.position"
    )
    education: Mapped[list["CandidateEducation"]] = relationship(
        cascade="all, delete-orphan", lazy="selectin", order_by="CandidateEducation.position"
    )


class CandidateSkill(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "candidate_skills"
    __table_args__ = (Index("uq_candidate_skill_key", "profile_id", "name_key", unique=True),)

    profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    name_key: Mapped[str] = mapped_column(String(100), nullable=False)
    source: Mapped[str] = mapped_column(String(20), nullable=False, server_default="user")


class CandidateExperience(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "candidate_experience"

    profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False
    )
    position: Mapped[int] = mapped_column(nullable=False, server_default="0")
    company: Mapped[str] = mapped_column(String(200), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    dates: Mapped[str | None] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text, nullable=False, server_default="")


class CandidateEducation(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "candidate_education"

    profile_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("candidate_profiles.id", ondelete="CASCADE"), nullable=False
    )
    position: Mapped[int] = mapped_column(nullable=False, server_default="0")
    institution: Mapped[str] = mapped_column(String(200), nullable=False)
    degree: Mapped[str] = mapped_column(String(200), nullable=False, server_default="")
    dates: Mapped[str | None] = mapped_column(String(100))


class Resume(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "resumes"
    __table_args__ = (Index("ix_resumes_user_id", "user_id"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(nullable=False)
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="pending")
    error: Mapped[str | None] = mapped_column(Text)
    raw_text: Mapped[str | None] = mapped_column(Text)

    facts: Mapped[list["ResumeFact"]] = relationship(cascade="all, delete-orphan", lazy="selectin")


class ResumeFact(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "resume_facts"
    __table_args__ = (Index("ix_resume_facts_resume_id", "resume_id"),)

    resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(30), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    data: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False, server_default="{}")
