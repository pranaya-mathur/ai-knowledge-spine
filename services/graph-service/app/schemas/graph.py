from __future__ import annotations

from pydantic import BaseModel


class GraphNodeRead(BaseModel):
    claim_id: str
    canonical_text: str
    claim_type: str
    molecule_id: str | None = None
    disease_id: str | None = None
    population_id: str | None = None
    geography_id: str | None = None


class GraphEdgeRead(BaseModel):
    relationship_id: str | None = None
    from_claim_id: str
    to_claim_id: str
    relation_type: str
    depth: int | None = None
    relation_metadata: dict = {}


class NeighborhoodResponse(BaseModel):
    root_claim_id: str
    max_depth: int
    nodes: list[GraphNodeRead]
    edges: list[GraphEdgeRead]


class ContradictionResponse(BaseModel):
    claim_id: str
    contradictions: list[GraphEdgeRead]


class PathResponse(BaseModel):
    source_claim_id: str
    target_claim_id: str
    paths: list[list[GraphEdgeRead]]
