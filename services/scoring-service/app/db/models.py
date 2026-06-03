from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Enum as SqlEnum, Float, ForeignKey, Index, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class StrengthBand(str, Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class Claim(Base):
    __tablename__ = "claims"

    claim_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    canonical_text: Mapped[str] = mapped_column(Text, nullable=False)
    claim_type: Mapped[str] = mapped_column(String(64), nullable=False)
    disease_id: Mapped[str | None] = mapped_column(String(64))
    molecule_id: Mapped[str | None] = mapped_column(String(64))
    population_id: Mapped[str | None] = mapped_column(String(64))
    geography_id: Mapped[str | None] = mapped_column(String(64))
    approval_state: Mapped[str] = mapped_column(String(32), nullable=False)
    sme_validated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    primary_source_id: Mapped[str | None] = mapped_column(String(128))
    current_evidence_score: Mapped[float | None] = mapped_column(Float)
    strength_band: Mapped[StrengthBand | None] = mapped_column(SqlEnum(StrengthBand))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class EvidenceAssessment(Base):
    __tablename__ = "evidence_assessments"

    assessment_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    claim_id: Mapped[str] = mapped_column(String(36), ForeignKey("claims.claim_id", ondelete="CASCADE"), nullable=False)
    source_prior_score: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)
    recency_score: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)
    approval_score: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)
    sme_score: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)
    consistency_score: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)
    audience_fit_score: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)
    geography_fit_score: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)
    penalty_score: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)
    evidence_score: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)
    strength_band: Mapped[StrengthBand] = mapped_column(SqlEnum(StrengthBand), nullable=False)
    explanation_json: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    scored_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    __table_args__ = (
        Index("ix_evidence_assessments_claim_id", "claim_id"),
        Index("ix_evidence_assessments_evidence_score", "evidence_score"),
        Index("ix_evidence_assessments_strength_band", "strength_band"),
    )
