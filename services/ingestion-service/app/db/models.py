from __future__ import annotations

from datetime import UTC, date, datetime
from enum import Enum
from typing import Optional
from uuid import uuid4

from sqlalchemy import Boolean, Date, DateTime, Enum as SqlEnum, ForeignKey, Index, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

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


class AudienceScope(str, Enum):
    HCP = "HCP"
    PATIENT = "Patient"
    INTERNAL = "Internal"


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


class HygieneStatus(str, Enum):
    PENDING_REVIEW = "pending_review"
    ACTIVE = "active"
    DUPLICATE = "duplicate"
    QUARANTINED = "quarantined"
    SUPERSEDED = "superseded"


class ParserStatus(str, Enum):
    PENDING = "pending"
    PARSED = "parsed"
    FAILED = "failed"


class Source(Base):
    __tablename__ = "sources"

    source_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    source_class: Mapped[SourceClass] = mapped_column(SqlEnum(SourceClass), nullable=False)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    therapy_area: Mapped[str] = mapped_column(String(128), nullable=False)
    molecule: Mapped[Optional[str]] = mapped_column(String(128))
    geography: Mapped[str] = mapped_column(String(128), nullable=False)
    audience_scope: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    sensitivity_class: Mapped[SensitivityClass] = mapped_column(SqlEnum(SensitivityClass), nullable=False)
    approval_state: Mapped[ApprovalState] = mapped_column(SqlEnum(ApprovalState), nullable=False)
    current_version_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("source_versions.version_id", ondelete="SET NULL", use_alter=True, name="fk_sources_current_version_id"),
    )
    effective_date: Mapped[Optional[date]] = mapped_column(Date)
    expiry_date: Mapped[Optional[date]] = mapped_column(Date)
    hygiene_status: Mapped[HygieneStatus] = mapped_column(
        SqlEnum(HygieneStatus),
        nullable=False,
        default=HygieneStatus.PENDING_REVIEW,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
        nullable=False,
    )

    current_version: Mapped[Optional["SourceVersion"]] = relationship(
        "SourceVersion",
        foreign_keys=[current_version_id],
        post_update=True,
    )
    versions: Mapped[list["SourceVersion"]] = relationship(
        "SourceVersion",
        back_populates="source",
        foreign_keys="SourceVersion.source_id",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_sources_source_class", "source_class"),
        Index("ix_sources_therapy_area", "therapy_area"),
        Index("ix_sources_geography", "geography"),
        Index("ix_sources_approval_state", "approval_state"),
        Index("ix_sources_hygiene_status", "hygiene_status"),
    )


class SourceVersion(Base):
    __tablename__ = "source_versions"

    version_id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    source_id: Mapped[str] = mapped_column(
        String(128),
        ForeignKey("sources.source_id", ondelete="CASCADE"),
        nullable=False,
    )
    version_label: Mapped[str] = mapped_column(String(128), nullable=False)
    approval_state: Mapped[ApprovalState] = mapped_column(SqlEnum(ApprovalState), nullable=False)
    approval_date: Mapped[Optional[date]] = mapped_column(Date)
    is_latest_approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_superseded: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    checksum: Mapped[Optional[str]] = mapped_column(String(128))
    storage_uri: Mapped[Optional[str]] = mapped_column(String(1024))
    parser_status: Mapped[ParserStatus] = mapped_column(SqlEnum(ParserStatus), nullable=False, default=ParserStatus.PENDING)
    quarantine_reason: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    source: Mapped[Source] = relationship("Source", back_populates="versions", foreign_keys=[source_id])

    __table_args__ = (
        Index("ix_source_versions_source_id", "source_id"),
        Index("ix_source_versions_approval_state", "approval_state"),
        Index("ix_source_versions_is_latest_approved", "is_latest_approved"),
    )
