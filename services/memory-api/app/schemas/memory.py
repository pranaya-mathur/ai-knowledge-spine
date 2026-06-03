from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class MemorySearchRequest(BaseModel):
    question: str
    user_role: str
    audience: str
    geography: str
    therapy_area: str
    min_evidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    max_sources: int = Field(default=5, ge=1, le=20)
    allowed_source_classes: list[str] | None = None
    policy_profile: str | None = None


class MemoryCitation(BaseModel):
    source_id: str
    chunk_id: str
    section_path: str
    page_range: str


class RankedClaim(BaseModel):
    claim_id: str
    text: str
    evidence_score: float
    strength_band: str | None = None
    sources: list[MemoryCitation]


class MemorySearchResponse(BaseModel):
    query_id: str
    decision: str
    ranked_claims: list[RankedClaim]
    citations: list[MemoryCitation]
    explanations: list[str]


class ClaimSupportChunk(BaseModel):
    chunk_id: str
    source_id: str
    text: str
    section_path: str
    page_range: str
    support_type: str


class ClaimConflict(BaseModel):
    relationship_id: str
    conflicting_claim_id: str
    relation_type: str
    relation_metadata: dict


class GraphNeighbor(BaseModel):
    claim_id: str
    canonical_text: str
    relation_type: str | None = None


class ClaimDetailResponse(BaseModel):
    claim_id: str
    canonical_text: str
    claim_type: str
    primary_source_id: str | None = None
    current_evidence_score: float | None = None
    strength_band: str | None = None
    supporting_chunks: list[ClaimSupportChunk]
    conflicting_sources: list[ClaimConflict]
    graph_neighborhood: list[GraphNeighbor]
    latest_evidence_assessment: dict | None = None


class ExplainRequest(BaseModel):
    query_id: str | None = None
    claim_id: str | None = None


class ExplainResponse(BaseModel):
    query_id: str | None = None
    claim_id: str | None = None
    selected_sources: list[str]
    excluded_sources: list[str]
    evidence_breakdown: dict | None = None
    policy_gating_outcome: str
    rationale: list[str]
    timestamp: datetime
