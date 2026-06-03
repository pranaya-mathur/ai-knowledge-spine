from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.scoring import EvidenceAssessmentCreate, EvidenceAssessmentRead, ScoringPreviewRequest, ScoringPreviewResponse
from app.services.assessment_store import AssessmentStore
from app.services.evidence import EvidenceScorer


router = APIRouter(prefix="/scoring", tags=["scoring"])
scorer = EvidenceScorer()


@router.post("/preview", response_model=ScoringPreviewResponse)
def preview_score(payload: ScoringPreviewRequest) -> ScoringPreviewResponse:
    computed = scorer.compute(payload, payload.reasons)
    return ScoringPreviewResponse(
        claim_id=payload.claim_id,
        score_breakdown=computed.breakdown,
        decision=computed.decision,
        explanation=computed.explanation,
    )


@router.post("/assessments", response_model=EvidenceAssessmentRead, status_code=status.HTTP_201_CREATED)
def create_assessment(payload: EvidenceAssessmentCreate, db: Session = Depends(get_db)) -> EvidenceAssessmentRead:
    store = AssessmentStore(db)
    try:
        assessment = store.create_assessment(payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return EvidenceAssessmentRead.model_validate(assessment)


@router.get("/claims/{claim_id}/latest", response_model=EvidenceAssessmentRead)
def get_latest_assessment(claim_id: str, db: Session = Depends(get_db)) -> EvidenceAssessmentRead:
    store = AssessmentStore(db)
    assessment = store.latest_assessment(claim_id)
    if not assessment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No evidence assessment found for claim {claim_id}")
    return EvidenceAssessmentRead.model_validate(assessment)
