from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.memory import ClaimDetailResponse, ExplainRequest, ExplainResponse, MemorySearchRequest, MemorySearchResponse
from app.services.memory import MemoryService


router = APIRouter(prefix="/memory", tags=["memory"])


@router.post("/search", response_model=MemorySearchResponse)
def search(payload: MemorySearchRequest, db: Session = Depends(get_db)) -> MemorySearchResponse:
    return MemoryService(db).search(payload)


@router.get("/claims/{claim_id}", response_model=ClaimDetailResponse)
def claim_detail(claim_id: str, db: Session = Depends(get_db)) -> ClaimDetailResponse:
    result = MemoryService(db).claim_detail(claim_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found")
    return result


@router.get("/claims", response_model=list[ClaimDetailResponse])
def claims_batch(ids: str, db: Session = Depends(get_db)) -> list[ClaimDetailResponse]:
    claim_ids = [cid.strip() for cid in ids.split(",") if cid.strip()]
    if not claim_ids:
        return []
    return MemoryService(db).get_claims_batch(claim_ids)


@router.post("/explain", response_model=ExplainResponse)
def explain(payload: ExplainRequest, db: Session = Depends(get_db)) -> ExplainResponse:
    result = MemoryService(db).explain(query_id=payload.query_id, claim_id=payload.claim_id)
    if not result:
        raise HTTPException(status_code=404, detail="Explain payload not found")
    return result
