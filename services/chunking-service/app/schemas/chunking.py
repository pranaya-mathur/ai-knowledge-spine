from __future__ import annotations

from pydantic import BaseModel, Field

from app.db.models import ClaimType


class ChunkPreviewRequest(BaseModel):
    source_id: str
    version_id: str
    source_class: str = Field(..., examples=["LBL", "SOP-MED", "GDL", "DOC-CSR"])
    therapy_area: str = Field(..., examples=["NSCLC"])
    geography_scope: str = Field(..., examples=["EU / EMA"])
    audience_suitability: list[str] = Field(default_factory=lambda: ["HCP", "Internal"])
    text: str = Field(..., description="Raw parsed text. Use [[PAGE:n]] markers when page-aware previews are needed.")
    max_tokens: int = Field(
        default=220,
        ge=40,
        le=1024,
        description="Soft upper bound on tokens per chunk. Long paragraphs are sub-split on sentence boundaries.",
    )
    overlap_tokens: int = Field(
        default=30,
        ge=0,
        le=256,
        description="Tokens of trailing overlap carried into the next sub-chunk for context continuity.",
    )
    min_tokens: int = Field(
        default=20,
        ge=1,
        le=200,
        description="Sub-chunks shorter than this are merged into the previous chunk to avoid stub fragments.",
    )


class ChunkCandidate(BaseModel):
    chunk_id: str
    source_id: str
    version_id: str
    text: str
    claim_type: ClaimType
    section_path: str
    page_start: int
    page_end: int
    token_count: int
    audience_fit: list[str]
    geography_fit: str
    therapy_area: str
    embedding_id: str | None = None


class ChunkPreviewResponse(BaseModel):
    chunk_count: int
    chunks: list[ChunkCandidate]


class ChunkEmbedRequest(BaseModel):
    texts: list[str] = Field(..., min_length=1, max_length=64)


class ChunkEmbeddingResult(BaseModel):
    text: str
    embedding: list[float]
    embedding_model: str
    dimensions: int


class ChunkEmbedResponse(BaseModel):
    embeddings: list[ChunkEmbeddingResult]
