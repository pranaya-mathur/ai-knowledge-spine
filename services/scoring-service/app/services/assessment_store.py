from __future__ import annotations

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.db.models import Claim, EvidenceAssessment
from app.schemas.scoring import EvidenceAssessmentCreate
from app.services.evidence import EvidenceScorer


class AssessmentStore:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.scorer = EvidenceScorer()

    def create_assessment(self, payload: EvidenceAssessmentCreate) -> EvidenceAssessment:
        claim = self.db.get(Claim, payload.claim_id)
        if not claim:
            raise LookupError(f"Claim {payload.claim_id} not found")

        computed = self.scorer.compute(payload, payload.reasons)
        assessment = EvidenceAssessment(
            claim_id=payload.claim_id,
            source_prior_score=payload.source_prior_score,
            recency_score=payload.recency_score,
            approval_score=payload.approval_score,
            sme_score=payload.sme_score,
            consistency_score=payload.consistency_score,
            audience_fit_score=payload.audience_fit_score,
            geography_fit_score=payload.geography_fit_score,
            penalty_score=payload.penalty_score,
            evidence_score=computed.breakdown.evidence_score,
            strength_band=computed.decision.strength_band,
            explanation_json=computed.explanation,
        )
        self.db.add(assessment)
        claim.current_evidence_score = computed.breakdown.evidence_score
        claim.strength_band = computed.decision.strength_band
        self.db.commit()
        self.db.refresh(assessment)
        return assessment

    def latest_assessment(self, claim_id: str) -> EvidenceAssessment | None:
        return self.db.scalar(
            select(EvidenceAssessment)
            .where(EvidenceAssessment.claim_id == claim_id)
            .order_by(desc(EvidenceAssessment.scored_at))
            .limit(1)
        )
