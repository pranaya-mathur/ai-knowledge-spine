from __future__ import annotations

from dataclasses import dataclass

from app.db.models import StrengthBand
from app.schemas.scoring import EvidenceFeatureInput, ScoreBreakdown, ScoreDecision


SOURCE_PRIOR_WEIGHT = 0.30
RECENCY_WEIGHT = 0.15
APPROVAL_WEIGHT = 0.20
SME_WEIGHT = 0.10
CONSISTENCY_WEIGHT = 0.15
AUDIENCE_FIT_WEIGHT = 0.05
GEOGRAPHY_FIT_WEIGHT = 0.05

WITHDRAWN_OR_BLOCKED_PENALTY = 0.35
CONTRADICTION_PENALTY = 0.20
GEOGRAPHY_MISMATCH_PENALTY = 0.15
AUDIENCE_MISUSE_PENALTY = 0.15
SUPERSEDED_SOURCE_PENALTY = 0.10

HIGH_THRESHOLD = 0.80
MEDIUM_THRESHOLD = 0.55


@dataclass
class ComputedScore:
    breakdown: ScoreBreakdown
    decision: ScoreDecision
    explanation: dict


class EvidenceScorer:
    def compute(self, features: EvidenceFeatureInput, reasons: list[str] | None = None) -> ComputedScore:
        source_prior_contribution = round(features.source_prior_score * SOURCE_PRIOR_WEIGHT, 4)
        recency_contribution = round(features.recency_score * RECENCY_WEIGHT, 4)
        approval_contribution = round(features.approval_score * APPROVAL_WEIGHT, 4)
        sme_contribution = round(features.sme_score * SME_WEIGHT, 4)
        consistency_contribution = round(features.consistency_score * CONSISTENCY_WEIGHT, 4)
        audience_fit_contribution = round(features.audience_fit_score * AUDIENCE_FIT_WEIGHT, 4)
        geography_fit_contribution = round(features.geography_fit_score * GEOGRAPHY_FIT_WEIGHT, 4)
        penalty_applied = round(features.penalty_score, 4)

        evidence_score = round(
            source_prior_contribution
            + recency_contribution
            + approval_contribution
            + sme_contribution
            + consistency_contribution
            + audience_fit_contribution
            + geography_fit_contribution
            - penalty_applied,
            4,
        )
        evidence_score = max(0.0, min(1.0, evidence_score))

        breakdown = ScoreBreakdown(
            source_prior_contribution=source_prior_contribution,
            recency_contribution=recency_contribution,
            approval_contribution=approval_contribution,
            sme_contribution=sme_contribution,
            consistency_contribution=consistency_contribution,
            audience_fit_contribution=audience_fit_contribution,
            geography_fit_contribution=geography_fit_contribution,
            penalty_applied=penalty_applied,
            evidence_score=evidence_score,
        )
        decision = self._decision_for_score(evidence_score)
        explanation = {
            "input_features": features.model_dump(),
            "weights": {
                "source_prior": SOURCE_PRIOR_WEIGHT,
                "recency": RECENCY_WEIGHT,
                "approval": APPROVAL_WEIGHT,
                "sme": SME_WEIGHT,
                "consistency": CONSISTENCY_WEIGHT,
                "audience_fit": AUDIENCE_FIT_WEIGHT,
                "geography_fit": GEOGRAPHY_FIT_WEIGHT,
            },
            "penalty_reference": {
                "withdrawn_or_blocked": WITHDRAWN_OR_BLOCKED_PENALTY,
                "contradiction": CONTRADICTION_PENALTY,
                "geography_mismatch": GEOGRAPHY_MISMATCH_PENALTY,
                "audience_misuse": AUDIENCE_MISUSE_PENALTY,
                "superseded_source": SUPERSEDED_SOURCE_PENALTY,
            },
            "reasons": reasons or [],
            "runtime_decision": decision.model_dump(),
        }
        return ComputedScore(breakdown=breakdown, decision=decision, explanation=explanation)

    @staticmethod
    def _decision_for_score(score: float) -> ScoreDecision:
        if score >= HIGH_THRESHOLD:
            return ScoreDecision(
                strength_band=StrengthBand.HIGH,
                runtime_decision="allow_strong_support",
                guidance="Eligible for strong answer support.",
            )
        if score >= MEDIUM_THRESHOLD:
            return ScoreDecision(
                strength_band=StrengthBand.MEDIUM,
                runtime_decision="allow_with_caution",
                guidance="Allowed with caution and explicit traceability.",
            )
        return ScoreDecision(
            strength_band=StrengthBand.LOW,
            runtime_decision="block_or_route_sme",
            guidance="Blocked from unsupported use or routed for SME review.",
        )
