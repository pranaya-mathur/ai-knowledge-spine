from __future__ import annotations

from pydantic import BaseModel, Field


class RetrievalRequest(BaseModel):
    question: str
    user_role: str
    audience: str
    geography: str
    therapy_area: str
    policy_profile: str | None = None
    min_evidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    max_sources: int = Field(default=5, ge=1, le=20)
    allowed_source_classes: list[str] | None = None
    query_embedding: list[float] | None = None
    claim_type: str | None = None
    molecule: str | None = None


class RetrievalCandidate(BaseModel):
    chunk_id: str
    claim_id: str | None = None
    source_id: str
    source_class: str
    claim_type: str
    section_path: str
    text: str
    lexical_score: float
    vector_score: float
    evidence_score: float
    graph_bonus: float
    final_score: float
    strength_band: str | None = None
    citations: list[str]


class RetrievalDecision(BaseModel):
    outcome: str
    label_requirement_satisfied: bool
    rationale: list[str]


class RetrievalResponse(BaseModel):
    query_id: str
    intent: str
    decision: RetrievalDecision
    candidates: list[RetrievalCandidate]
    excluded_sources: list[str]
