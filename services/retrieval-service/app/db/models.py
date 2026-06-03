from __future__ import annotations

from datetime import UTC, date, datetime
from enum import Enum
from uuid import uuid4

from sqlalchemy import Boolean, Date, DateTime, Enum as SqlEnum, Float, ForeignKey, Index, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class SourceClass(str, Enum):
    LBL = "LBL"
    GDL = "GDL"
    SOP_MED = "SOP-MED"
    DOC_CSR = "DOC-CSR"
    RMP = "RMP"
    PK_SUMMARY = "PK-SUMMARY"
    MI_FAQ = "MI-FAQ"
    MED_AFF = "MED-AFF"
    TREATMENT_ALGO = "TREATMENT-ALGO"
    SME_NOTE = "SME-NOTE"


class SensitivityClass(str, Enum):
    EXTERNAL = "external"
    INTERNAL_ONLY = "internal_only"
    RESTRICTED = "restricted"


class ApprovalState(str, Enum):
    DRAFT = "draft"
    APPROVED = "approved"
    EXPIRED = "expired"
    WITHDRAWN = "withdrawn"
    SUPERSEDED = "superseded"
    QUARANTINED = "quarantined"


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
    SUPPORTED_BY = "SUPPORTED_BY"
    CONTRADICTED_BY = "CONTRADICTED_BY"


class Source(Base):
    __tablename__ = "sources"

    source_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    source_class: Mapped[SourceClass] = mapped_column(SqlEnum(SourceClass), nullable=False)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    therapy_area: Mapped[str] = mapped_column(String(128), nullable=False)
    molecule: Mapped[str | None] = mapped_column(String(128))
    geography: Mapped[str] = mapped_column(String(128), nullable=False)
    audience_scope: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    sensitivity_class: Mapped[SensitivityClass] = mapped_column(SqlEnum(SensitivityClass), nullable=False)
    approval_state: Mapped[ApprovalState] = mapped_column(SqlEnum(ApprovalState), nullable=False)
    current_version_id: Mapped[str | None] = mapped_column(String(36))
    effective_date: Mapped[date | None] = mapped_column(Date)
    expiry_date: Mapped[date | None] = mapped_column(Date)
    hygiene_status: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class SourceVersion(Base):
    __tablename__ = "source_versions"

    version_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(128), ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False)
    version_label: Mapped[str] = mapped_column(String(128), nullable=False)
    approval_state: Mapped[ApprovalState] = mapped_column(SqlEnum(ApprovalState), nullable=False)
    approval_date: Mapped[date | None] = mapped_column(Date)
    is_latest_approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_superseded: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    checksum: Mapped[str | None] = mapped_column(String(128))
    storage_uri: Mapped[str | None] = mapped_column(String(1024))
    parser_status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    quarantine_reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Chunk(Base):
    __tablename__ = "chunks"

    chunk_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(128), ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False)
    version_id: Mapped[str] = mapped_column(String(36), ForeignKey("source_versions.version_id", ondelete="CASCADE"), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    claim_type: Mapped[ClaimType] = mapped_column(SqlEnum(ClaimType), nullable=False)
    section_path: Mapped[str] = mapped_column(String(512), nullable=False)
    page_start: Mapped[int] = mapped_column(nullable=False)
    page_end: Mapped[int] = mapped_column(nullable=False)
    token_count: Mapped[int] = mapped_column(nullable=False)
    audience_fit: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    geography_fit: Mapped[str] = mapped_column(String(128), nullable=False)
    therapy_area: Mapped[str] = mapped_column(String(128), nullable=False)
    embedding_id: Mapped[str | None] = mapped_column(String(128))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    __table_args__ = (
        Index("ix_chunks_source_id", "source_id"),
        Index("ix_chunks_claim_type", "claim_type"),
        Index("ix_chunks_therapy_area", "therapy_area"),
    )


class ChunkEmbedding(Base):
    __tablename__ = "chunk_embeddings"

    chunk_id: Mapped[str] = mapped_column(String(36), ForeignKey("chunks.chunk_id", ondelete="CASCADE"), primary_key=True)
    embedding_id: Mapped[str] = mapped_column(String(128), nullable=False)
    embedding_vector: Mapped[list[float]] = mapped_column(JSON, nullable=False)
    embedding_model: Mapped[str] = mapped_column(String(128), nullable=False, default="test-embedding")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Claim(Base):
    __tablename__ = "claims"

    claim_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    canonical_text: Mapped[str] = mapped_column(Text, nullable=False)
    claim_type: Mapped[ClaimType] = mapped_column(SqlEnum(ClaimType), nullable=False)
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


class ClaimEvidenceLink(Base):
    __tablename__ = "claim_evidence_links"

    claim_id: Mapped[str] = mapped_column(String(36), ForeignKey("claims.claim_id", ondelete="CASCADE"), primary_key=True)
    chunk_id: Mapped[str] = mapped_column(String(36), ForeignKey("chunks.chunk_id", ondelete="CASCADE"), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(128), ForeignKey("sources.source_id", ondelete="CASCADE"), nullable=False)
    support_type: Mapped[SupportType] = mapped_column(SqlEnum(SupportType), nullable=False, default=SupportType.SUPPORTING)
    extraction_confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    is_primary_support: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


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


class ClaimRelationship(Base):
    __tablename__ = "claim_relationships"

    relationship_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    from_claim_id: Mapped[str] = mapped_column(String(36), ForeignKey("claims.claim_id", ondelete="CASCADE"), nullable=False)
    to_claim_id: Mapped[str] = mapped_column(String(36), ForeignKey("claims.claim_id", ondelete="CASCADE"), nullable=False)
    relation_type: Mapped[GraphRelationType] = mapped_column(SqlEnum(GraphRelationType), nullable=False)
    relation_metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
