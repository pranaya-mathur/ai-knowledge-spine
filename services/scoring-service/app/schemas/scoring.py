from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.db.models import StrengthBand


class EvidenceFeatureInput(BaseModel):
    source_prior_score: float = Field(..., ge=0.0, le=1.0)
    recency_score: float = Field(..., ge=0.0, le=1.0)
    approval_score: float = Field(..., ge=0.0, le=1.0)
    sme_score: float = Field(..., ge=0.0, le=1.0)
    consistency_score: float = Field(..., ge=0.0, le=1.0)
    audience_fit_score: float = Field(..., ge=0.0, le=1.0)
    geography_fit_score: float = Field(..., ge=0.0, le=1.0)
    penalty_score: float = Field(..., ge=0.0, le=1.0)


class ScoringPreviewRequest(EvidenceFeatureInput):
    claim_id: str | None = None
    source_id: str | None = None
    reasons: list[str] = Field(default_factory=list)


class ScoreDecision(BaseModel):
    strength_band: StrengthBand
    runtime_decision: str
    guidance: str


class ScoreBreakdown(BaseModel):
    source_prior_contribution: float
    recency_contribution: float
    approval_contribution: float
    sme_contribution: float
    consistency_contribution: float
    audience_fit_contribution: float
    geography_fit_contribution: float
    penalty_applied: float
    evidence_score: float


class ScoringPreviewResponse(BaseModel):
    claim_id: str | None = None
    score_breakdown: ScoreBreakdown
    decision: ScoreDecision
    explanation: dict


class EvidenceAssessmentCreate(ScoringPreviewRequest):
    claim_id: str


class EvidenceAssessmentRead(BaseModel):
    assessment_id: str
    claim_id: str
    source_prior_score: float
    recency_score: float
    approval_score: float
    sme_score: float
    consistency_score: float
    audience_fit_score: float
    geography_fit_score: float
    penalty_score: float
    evidence_score: float
    strength_band: StrengthBand
    explanation_json: dict
    scored_at: datetime

    model_config = ConfigDict(from_attributes=True)
