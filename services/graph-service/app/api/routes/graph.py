from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.graph import ContradictionResponse, NeighborhoodResponse, PathResponse
from app.services.graph_queries import GraphQueryService


router = APIRouter(prefix="/graph", tags=["graph"])


@router.get("/claims/{claim_id}/neighborhood", response_model=NeighborhoodResponse)
def get_neighborhood(claim_id: str, depth: int = 2, db: Session = Depends(get_db)) -> NeighborhoodResponse:
    return GraphQueryService(db).neighborhood(claim_id, depth)


@router.get("/claims/{claim_id}/contradictions", response_model=ContradictionResponse)
def get_contradictions(claim_id: str, db: Session = Depends(get_db)) -> ContradictionResponse:
    return GraphQueryService(db).contradictions(claim_id)


@router.get("/claims/{claim_id}/paths/{target_claim_id}", response_model=PathResponse)
def get_paths(claim_id: str, target_claim_id: str, max_depth: int = 4, db: Session = Depends(get_db)) -> PathResponse:
    return GraphQueryService(db).shortest_paths(claim_id, target_claim_id, max_depth)
