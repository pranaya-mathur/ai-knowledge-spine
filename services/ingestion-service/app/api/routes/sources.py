from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.source import SourceCreate, SourceRead, SourceVersionCreate, SourceVersionRead
from app.services.source_registry import SourceRegistryService


router = APIRouter(prefix="/sources", tags=["sources"])


@router.post("", response_model=SourceRead, status_code=status.HTTP_201_CREATED)
def create_source(payload: SourceCreate, db: Session = Depends(get_db)) -> SourceRead:
    service = SourceRegistryService(db)
    try:
        source = service.create_source(payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return SourceRead.model_validate(source)


@router.post("/{source_id}/versions", response_model=SourceVersionRead, status_code=status.HTTP_201_CREATED)
def add_source_version(
    source_id: str,
    payload: SourceVersionCreate,
    db: Session = Depends(get_db),
) -> SourceVersionRead:
    service = SourceRegistryService(db)
    try:
        version = service.add_source_version(source_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return SourceVersionRead.model_validate(version)


@router.get("/{source_id}", response_model=SourceRead)
def get_source(source_id: str, db: Session = Depends(get_db)) -> SourceRead:
    service = SourceRegistryService(db)
    source = service.get_source(source_id)
    if not source:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Source {source_id} not found")
    return SourceRead.model_validate(source)
