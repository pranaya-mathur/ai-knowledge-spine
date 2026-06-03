from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import Select, select

from app.db.models import ApprovalState, SensitivityClass, Source, SourceClass, SourceVersion


BLOCKED_APPROVAL_STATES = {
    ApprovalState.DRAFT,
    ApprovalState.EXPIRED,
    ApprovalState.WITHDRAWN,
    ApprovalState.QUARANTINED,
}


@dataclass
class GovernanceResult:
    statement: Select
    excluded_reasons: list[str]


class GovernanceFilterService:
    def apply(
        self,
        audience: str,
        geography: str,
        therapy_area: str,
        allowed_source_classes: list[str] | None = None,
    ) -> GovernanceResult:
        stmt = (
            select(Source, SourceVersion)
            .join(SourceVersion, SourceVersion.version_id == Source.current_version_id)
            .where(Source.therapy_area == therapy_area)
            .where(Source.geography == geography)
            .where(Source.approval_state.not_in(BLOCKED_APPROVAL_STATES))
            .where(SourceVersion.approval_state == ApprovalState.APPROVED)
            .where(SourceVersion.is_latest_approved.is_(True))
        )
        excluded = [
            "Non-approved, expired, withdrawn, draft, or quarantined materials removed.",
            "Geography and therapy mismatches removed.",
        ]
        if audience != "Internal":
            stmt = stmt.where(Source.sensitivity_class != SensitivityClass.INTERNAL_ONLY)
            excluded.append("Internal-only sources removed for non-internal audience.")
        if allowed_source_classes:
            allowed = [SourceClass(source_class) for source_class in allowed_source_classes]
            stmt = stmt.where(Source.source_class.in_(allowed))
            excluded.append("Sources outside the allowed source-class list removed.")
        return GovernanceResult(statement=stmt, excluded_reasons=excluded)
