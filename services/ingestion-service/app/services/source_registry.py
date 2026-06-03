from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import ApprovalState, HygieneStatus, Source, SourceVersion
from app.schemas.source import SourceCreate, SourceVersionCreate


class SourceRegistryService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_source(self, payload: SourceCreate) -> Source:
        existing = self.db.get(Source, payload.source_id)
        if existing:
            raise ValueError(f"Source {payload.source_id} already exists")

        source = Source(
            source_id=payload.source_id,
            source_class=payload.source_class,
            title=payload.title,
            therapy_area=payload.therapy_area,
            molecule=payload.molecule,
            geography=payload.geography,
            audience_scope=[scope.value for scope in payload.audience_scope],
            sensitivity_class=payload.sensitivity_class,
            approval_state=payload.approval_state,
            effective_date=payload.effective_date,
            expiry_date=payload.expiry_date,
            hygiene_status=self._derive_hygiene_status(payload.approval_state),
        )
        self.db.add(source)
        self.db.commit()
        self.db.refresh(source)
        return source

    def add_source_version(self, source_id: str, payload: SourceVersionCreate) -> SourceVersion:
        source = self.db.get(Source, source_id)
        if not source:
            raise LookupError(f"Source {source_id} not found")

        if payload.approval_state == ApprovalState.APPROVED:
            current_versions = self.db.scalars(
                select(SourceVersion).where(
                    SourceVersion.source_id == source_id,
                    SourceVersion.is_latest_approved.is_(True),
                )
            ).all()
            for version in current_versions:
                version.is_latest_approved = False
                version.is_superseded = True

        version = SourceVersion(
            source_id=source_id,
            version_label=payload.version_label,
            approval_state=payload.approval_state,
            approval_date=payload.approval_date,
            is_latest_approved=payload.approval_state == ApprovalState.APPROVED,
            is_superseded=payload.approval_state == ApprovalState.SUPERSEDED,
            checksum=payload.checksum,
            storage_uri=payload.storage_uri,
            parser_status=payload.parser_status,
            quarantine_reason=payload.quarantine_reason,
        )
        self.db.add(version)
        self.db.flush()

        source.current_version_id = version.version_id if version.is_latest_approved else source.current_version_id
        source.approval_state = payload.approval_state
        source.hygiene_status = self._derive_hygiene_status(payload.approval_state, payload.quarantine_reason)

        self.db.commit()
        self.db.refresh(version)
        return version

    def get_source(self, source_id: str) -> Source | None:
        return self.db.scalar(
            select(Source)
            .options(selectinload(Source.versions))
            .where(Source.source_id == source_id)
        )

    @staticmethod
    def _derive_hygiene_status(
        approval_state: ApprovalState,
        quarantine_reason: str | None = None,
    ) -> HygieneStatus:
        if quarantine_reason or approval_state in {ApprovalState.DRAFT, ApprovalState.EXPIRED, ApprovalState.WITHDRAWN, ApprovalState.QUARANTINED}:
            return HygieneStatus.QUARANTINED
        if approval_state == ApprovalState.SUPERSEDED:
            return HygieneStatus.SUPERSEDED
        return HygieneStatus.ACTIVE
