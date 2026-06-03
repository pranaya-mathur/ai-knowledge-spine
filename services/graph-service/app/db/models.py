from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from uuid import uuid4

from sqlalchemy import DateTime, Enum as SqlEnum, ForeignKey, Index, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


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


class Disease(Base):
    __tablename__ = "diseases"

    disease_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    therapy_area: Mapped[str] = mapped_column(String(128), nullable=False)


class Molecule(Base):
    __tablename__ = "molecules"

    molecule_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)


class Population(Base):
    __tablename__ = "populations"

    population_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)


class Geography(Base):
    __tablename__ = "geographies"

    geography_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    regulatory_scope: Mapped[str] = mapped_column(String(128), nullable=False)


class Study(Base):
    __tablename__ = "studies"

    study_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)


class Endpoint(Base):
    __tablename__ = "endpoints"

    endpoint_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)


class SafetyRisk(Base):
    __tablename__ = "safety_risks"

    risk_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)


class Claim(Base):
    __tablename__ = "claims"

    claim_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    canonical_text: Mapped[str] = mapped_column(Text, nullable=False)
    claim_type: Mapped[str] = mapped_column(String(64), nullable=False)
    disease_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("diseases.disease_id", ondelete="SET NULL"))
    molecule_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("molecules.molecule_id", ondelete="SET NULL"))
    population_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("populations.population_id", ondelete="SET NULL"))
    geography_id: Mapped[str | None] = mapped_column(String(64), ForeignKey("geographies.geography_id", ondelete="SET NULL"))
    approval_state: Mapped[str] = mapped_column(String(32), nullable=False)
    primary_source_id: Mapped[str | None] = mapped_column(String(128))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ClaimStudyLink(Base):
    __tablename__ = "claim_study_links"

    claim_id: Mapped[str] = mapped_column(String(36), ForeignKey("claims.claim_id", ondelete="CASCADE"), primary_key=True)
    study_id: Mapped[str] = mapped_column(String(64), ForeignKey("studies.study_id", ondelete="CASCADE"), primary_key=True)


class ClaimEndpointLink(Base):
    __tablename__ = "claim_endpoint_links"

    claim_id: Mapped[str] = mapped_column(String(36), ForeignKey("claims.claim_id", ondelete="CASCADE"), primary_key=True)
    endpoint_id: Mapped[str] = mapped_column(String(64), ForeignKey("endpoints.endpoint_id", ondelete="CASCADE"), primary_key=True)


class ClaimRiskLink(Base):
    __tablename__ = "claim_risk_links"

    claim_id: Mapped[str] = mapped_column(String(36), ForeignKey("claims.claim_id", ondelete="CASCADE"), primary_key=True)
    risk_id: Mapped[str] = mapped_column(String(64), ForeignKey("safety_risks.risk_id", ondelete="CASCADE"), primary_key=True)


class MoleculeDiseaseLink(Base):
    __tablename__ = "molecule_disease_links"

    molecule_id: Mapped[str] = mapped_column(String(64), ForeignKey("molecules.molecule_id", ondelete="CASCADE"), primary_key=True)
    disease_id: Mapped[str] = mapped_column(String(64), ForeignKey("diseases.disease_id", ondelete="CASCADE"), primary_key=True)
    relation_type: Mapped[GraphRelationType] = mapped_column(SqlEnum(GraphRelationType), nullable=False)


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
