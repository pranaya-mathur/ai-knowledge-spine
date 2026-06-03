from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.db.models import ApprovalState, AudienceScope, HygieneStatus, ParserStatus, SensitivityClass, SourceClass


class SourceCreate(BaseModel):
    source_id: str = Field(..., examples=["LBL-NSCLC-DRUGA-EMA-2024"])
    source_class: SourceClass
    title: str
    therapy_area: str = Field(..., examples=["NSCLC"])
    molecule: Optional[str] = None
    geography: str = Field(..., examples=["EU / EMA"])
    audience_scope: list[AudienceScope]
    sensitivity_class: SensitivityClass
    approval_state: ApprovalState
    effective_date: Optional[date] = None
    expiry_date: Optional[date] = None


class SourceVersionCreate(BaseModel):
    version_label: str
    approval_state: ApprovalState
    approval_date: Optional[date] = None
    checksum: Optional[str] = None
    storage_uri: Optional[str] = None
    parser_status: ParserStatus = ParserStatus.PENDING
    quarantine_reason: Optional[str] = None


class SourceVersionRead(BaseModel):
    version_id: str
    source_id: str
    version_label: str
    approval_state: ApprovalState
    approval_date: Optional[date]
    is_latest_approved: bool
    is_superseded: bool
    checksum: Optional[str]
    storage_uri: Optional[str]
    parser_status: ParserStatus
    quarantine_reason: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SourceRead(BaseModel):
    source_id: str
    source_class: SourceClass
    title: str
    therapy_area: str
    molecule: Optional[str]
    geography: str
    audience_scope: list[str]
    sensitivity_class: SensitivityClass
    approval_state: ApprovalState
    current_version_id: Optional[str]
    effective_date: Optional[date]
    expiry_date: Optional[date]
    hygiene_status: HygieneStatus
    created_at: datetime
    updated_at: datetime
    versions: list[SourceVersionRead] = []

    model_config = ConfigDict(from_attributes=True)
