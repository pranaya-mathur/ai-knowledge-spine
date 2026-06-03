"""Typed request and response models for the Memory API SDK."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# POST /memory/search
# ---------------------------------------------------------------------------

class SearchRequest(BaseModel):
    question: str = Field(..., description="Natural-language question to answer.")
    user_role: str = Field(..., description="Caller role — maps to audience via governance rules.")
    audience: str = Field(..., description="Target audience: HCP | Patient | Internal.")
    geography: str = Field(..., description="Target geography, e.g. 'EU / EMA'.")
    therapy_area: str = Field(..., description="Therapy area, e.g. 'NSCLC'.")
    min_evidence_score: float = Field(default=0.55, ge=0.0, le=1.0)
    max_sources: int = Field(default=5, ge=1, le=20)
    allowed_source_classes: list[str] | None = Field(
        default=None,
        description="Restrict retrieval to these source classes (e.g. ['LBL', 'GDL']).",
    )
    policy_profile: str = Field(
        default="mi_standard",
        description="Governance policy profile: mi_standard | internal_review | rd_review | commercial_standard.",
    )
    query_embedding: list[float] | None = Field(
        default=None,
        description="Optional pre-computed query embedding. Generated server-side if omitted.",
    )


class SourceCitation(BaseModel):
    source_id: str
    chunk_id: str
    section_path: str | None = None
    page_range: str | None = None


class RankedClaim(BaseModel):
    claim_id: str
    text: str
    evidence_score: float
    strength_band: str  # High | Medium | Low
    claim_type: str
    sources: list[SourceCitation] = Field(default_factory=list)


class SearchResponse(BaseModel):
    query_id: str
    decision: str  # allow | route_sme_review | deny_no_sources
    intent: str | None = None
    ranked_claims: list[RankedClaim] = Field(default_factory=list)
    citations: list[SourceCitation] = Field(default_factory=list)
    explanations: list[str] = Field(default_factory=list)
    excluded_sources: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# GET /memory/claims/{id}
# ---------------------------------------------------------------------------

class ClaimDetail(BaseModel):
    claim_id: str
    canonical_text: str
    claim_type: str
    molecule_id: str | None = None
    disease_id: str | None = None
    geography_id: str | None = None
    approval_state: str
    current_evidence_score: float
    strength_band: str
    primary_source_id: str | None = None
    supporting_chunks: list[dict[str, Any]] = Field(default_factory=list)
    conflicting_claims: list[dict[str, Any]] = Field(default_factory=list)
    graph_neighborhood: list[dict[str, Any]] = Field(default_factory=list)
    latest_evidence_assessment: dict[str, Any] | None = None


# ---------------------------------------------------------------------------
# POST /memory/explain
# ---------------------------------------------------------------------------

class ExplainRequest(BaseModel):
    query_id: str = Field(..., description="query_id from a prior /memory/search response.")


class ExplainResponse(BaseModel):
    query_id: str
    selected_sources: list[dict[str, Any]] = Field(default_factory=list)
    excluded_sources: list[dict[str, Any]] = Field(default_factory=list)
    evidence_score_breakdown: dict[str, Any] = Field(default_factory=dict)
    policy_gating_outcome: str | None = None
    explanations: list[str] = Field(default_factory=list)
