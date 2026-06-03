from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Optional
from uuid import uuid4

from sqlalchemy import Boolean, DateTime, Enum as SqlEnum, Float, ForeignKey, Index, Integer, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class ClaimType(str, Enum):
    EFFICACY = "efficacy"
    SAFETY = "safety"
    DOSE = "dose"
    BIOMARKER = "biomarker"
    MONITORING = "monitoring"
    INTERACTION = "interaction"
    LINE_OF_THERAPY = "line_of_therapy"
    COMPARISON_BOUNDARY = "comparison_boundary"


class StrengthBand(str, Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"


class SupportType(str, Enum):
    PRIMARY = "primary"
    SUPPORTING = "supporting"
    CONFLICTING = "conflicting"


class GraphRelationType(str, Enum):
    TREATS = "TREATS"
    EVIDENCE_FROM = "EVIDENCE_FROM"
    HAS_ENDPOINT = "HAS_ENDPOINT"
    HAS_RISK = "HAS_RISK"
    APPROVED_IN_REGION = "APPROVED_IN_REGION"
    APPLIES_TO_POPULATION = "APPLIES_TO_POPULATION"
    SUPPORTED_BY = "SUPPORTED_BY"
    CONTRADICTED_BY = "CONTRADICTED_BY"
    REPLACES_VERSION = "REPLACES_VERSION"
    EXTRACTED_FROM = "EXTRACTED_FROM"
    VISIBLE_TO_AUDIENCE = "VISIBLE_TO_AUDIENCE"


class Chunk(Base):
    __tablename__ = "chunks"

    chunk_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    source_id: Mapped[str] = mapped_column(String(128), ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False)
    version_id: Mapped[str] = mapped_column(String(36), ForeignKey("source_versions.version_id", ondelete="CASCADE"), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    claim_type: Mapped[ClaimType] = mapped_column(SqlEnum(ClaimType), nullable=False)
    section_path: Mapped[str] = mapped_column(String(512), nullable=False)
    page_start: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    page_end: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    token_count: Mapped[int] = mapped_column(Integer, nullable=False)
    audience_fit: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    geography_fit: Mapped[str] = mapped_column(String(128), nullable=False)
    therapy_area: Mapped[str] = mapped_column(String(128), nullable=False)
    embedding_id: Mapped[Optional[str]] = mapped_column(String(128))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    __table_args__ = (
        Index("ix_chunks_source_id", "source_id"),
        Index("ix_chunks_version_id", "version_id"),
        Index("ix_chunks_claim_type", "claim_type"),
        Index("ix_chunks_therapy_area", "therapy_area"),
        Index("ix_chunks_geography_fit", "geography_fit"),
    )


class Claim(Base):
    __tablename__ = "claims"

    claim_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    canonical_text: Mapped[str] = mapped_column(Text, nullable=False)
    claim_type: Mapped[ClaimType] = mapped_column(SqlEnum(ClaimType), nullable=False)
    disease_id: Mapped[Optional[str]] = mapped_column(String(64))
    molecule_id: Mapped[Optional[str]] = mapped_column(String(64))
    population_id: Mapped[Optional[str]] = mapped_column(String(64))
    geography_id: Mapped[Optional[str]] = mapped_column(String(64))
    approval_state: Mapped[str] = mapped_column(String(32), nullable=False)
    sme_validated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    primary_source_id: Mapped[Optional[str]] = mapped_column(String(128), ForeignKey("sources.source_id", ondelete="SET NULL"))
    current_evidence_score: Mapped[Optional[float]] = mapped_column(Float)
    strength_band: Mapped[Optional[StrengthBand]] = mapped_column(SqlEnum(StrengthBand))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    __table_args__ = (
        Index("ix_claims_claim_type", "claim_type"),
        Index("ix_claims_molecule_id", "molecule_id"),
        Index("ix_claims_geography_id", "geography_id"),
        Index("ix_claims_current_evidence_score", "current_evidence_score"),
    )


class ClaimEvidenceLink(Base):
    __tablename__ = "claim_evidence_links"

    claim_id: Mapped[str] = mapped_column(String(36), ForeignKey("claims.claim_id", ondelete="CASCADE"), primary_key=True)
    chunk_id: Mapped[str] = mapped_column(String(36), ForeignKey("chunks.chunk_id", ondelete="CASCADE"), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(128), ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False)
    support_type: Mapped[SupportType] = mapped_column(SqlEnum(SupportType), nullable=False, default=SupportType.SUPPORTING)
    extraction_confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    is_primary_support: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    __table_args__ = (
        Index("ix_claim_evidence_links_source_id", "source_id"),
        Index("ix_claim_evidence_links_support_type", "support_type"),
    )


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


class ClaimRelationship(Base):
    __tablename__ = "claim_relationships"

    relationship_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    from_claim_id: Mapped[str] = mapped_column(String(36), ForeignKey("claims.claim_id", ondelete="CASCADE"), nullable=False)
    to_claim_id: Mapped[str] = mapped_column(String(36), ForeignKey("claims.claim_id", ondelete="CASCADE"), nullable=False)
    relation_type: Mapped[GraphRelationType] = mapped_column(SqlEnum(GraphRelationType), nullable=False)
    relation_metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    __table_args__ = (
        Index("ix_claim_relationships_from_claim_id", "from_claim_id"),
        Index("ix_claim_relationships_to_claim_id", "to_claim_id"),
        Index("ix_claim_relationships_relation_type", "relation_type"),
    )
