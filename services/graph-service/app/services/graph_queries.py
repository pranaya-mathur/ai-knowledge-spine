from __future__ import annotations

from collections import defaultdict

from sqlalchemy import and_, literal, or_, select
from sqlalchemy.orm import Session

from app.db.models import Claim, ClaimRelationship, GraphRelationType
from app.schemas.graph import ContradictionResponse, GraphEdgeRead, GraphNodeRead, NeighborhoodResponse, PathResponse


class GraphQueryService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def neighborhood(self, claim_id: str, depth: int = 2) -> NeighborhoodResponse:
        edges_cte = (
            select(
                ClaimRelationship.relationship_id.label("relationship_id"),
                ClaimRelationship.from_claim_id.label("from_claim_id"),
                ClaimRelationship.to_claim_id.label("to_claim_id"),
                ClaimRelationship.relation_type.label("relation_type"),
                ClaimRelationship.relation_metadata.label("relation_metadata"),
                literal(1).label("depth"),
            )
            .where(
                or_(
                    ClaimRelationship.from_claim_id == claim_id,
                    ClaimRelationship.to_claim_id == claim_id,
                )
            )
            .cte(name="graph_walk", recursive=True)
        )

        edges_alias = ClaimRelationship.__table__.alias("cr")
        recursive_step = (
            select(
                edges_alias.c.relationship_id,
                edges_alias.c.from_claim_id,
                edges_alias.c.to_claim_id,
                edges_alias.c.relation_type,
                edges_alias.c.relation_metadata,
                (edges_cte.c.depth + 1).label("depth"),
            )
            .where(
                and_(
                    edges_cte.c.depth < depth,
                    or_(
                        edges_alias.c.from_claim_id == edges_cte.c.to_claim_id,
                        edges_alias.c.to_claim_id == edges_cte.c.from_claim_id,
                        edges_alias.c.from_claim_id == edges_cte.c.from_claim_id,
                        edges_alias.c.to_claim_id == edges_cte.c.to_claim_id,
                    ),
                )
            )
        )
        edges_cte = edges_cte.union_all(recursive_step)

        edge_rows = self.db.execute(select(edges_cte)).all()
        deduped_edges: dict[tuple[str | None, str, str, str], GraphEdgeRead] = {}
        claim_ids = {claim_id}
        for row in edge_rows:
            edge = GraphEdgeRead(
                relationship_id=row.relationship_id,
                from_claim_id=row.from_claim_id,
                to_claim_id=row.to_claim_id,
                relation_type=row.relation_type,
                depth=row.depth,
                relation_metadata=row.relation_metadata or {},
            )
            key = (edge.relationship_id, edge.from_claim_id, edge.to_claim_id, edge.relation_type)
            if key not in deduped_edges or (edge.depth or 99) < (deduped_edges[key].depth or 99):
                deduped_edges[key] = edge
            claim_ids.add(edge.from_claim_id)
            claim_ids.add(edge.to_claim_id)

        nodes = self.db.scalars(select(Claim).where(Claim.claim_id.in_(claim_ids))).all()
        return NeighborhoodResponse(
            root_claim_id=claim_id,
            max_depth=depth,
            nodes=[
                GraphNodeRead(
                    claim_id=node.claim_id,
                    canonical_text=node.canonical_text,
                    claim_type=node.claim_type,
                    molecule_id=node.molecule_id,
                    disease_id=node.disease_id,
                    population_id=node.population_id,
                    geography_id=node.geography_id,
                )
                for node in nodes
            ],
            edges=list(deduped_edges.values()),
        )

    def contradictions(self, claim_id: str) -> ContradictionResponse:
        rows = self.db.scalars(
            select(ClaimRelationship).where(
                ClaimRelationship.relation_type == GraphRelationType.CONTRADICTED_BY,
                or_(
                    ClaimRelationship.from_claim_id == claim_id,
                    ClaimRelationship.to_claim_id == claim_id,
                ),
            )
        ).all()
        return ContradictionResponse(
            claim_id=claim_id,
            contradictions=[
                GraphEdgeRead(
                    relationship_id=row.relationship_id,
                    from_claim_id=row.from_claim_id,
                    to_claim_id=row.to_claim_id,
                    relation_type=row.relation_type.value,
                    relation_metadata=row.relation_metadata or {},
                )
                for row in rows
            ],
        )

    def shortest_paths(self, source_claim_id: str, target_claim_id: str, max_depth: int = 4) -> PathResponse:
        path_cte = (
            select(
                ClaimRelationship.relationship_id.label("relationship_id"),
                ClaimRelationship.from_claim_id.label("from_claim_id"),
                ClaimRelationship.to_claim_id.label("to_claim_id"),
                ClaimRelationship.relation_type.label("relation_type"),
                ClaimRelationship.relation_metadata.label("relation_metadata"),
                (ClaimRelationship.from_claim_id + "->" + ClaimRelationship.to_claim_id).label("path_key"),
                ClaimRelationship.to_claim_id.label("current_claim_id"),
                literal(1).label("depth"),
            )
            .where(ClaimRelationship.from_claim_id == source_claim_id)
            .cte(name="path_walk", recursive=True)
        )

        rel_alias = ClaimRelationship.__table__.alias("cr")
        recursive_step = (
            select(
                rel_alias.c.relationship_id,
                rel_alias.c.from_claim_id,
                rel_alias.c.to_claim_id,
                rel_alias.c.relation_type,
                rel_alias.c.relation_metadata,
                (path_cte.c.path_key + "|" + rel_alias.c.from_claim_id + "->" + rel_alias.c.to_claim_id).label("path_key"),
                rel_alias.c.to_claim_id.label("current_claim_id"),
                (path_cte.c.depth + 1).label("depth"),
            )
            .where(
                and_(
                    path_cte.c.depth < max_depth,
                    rel_alias.c.from_claim_id == path_cte.c.current_claim_id,
                )
            )
        )
        path_cte = path_cte.union_all(recursive_step)

        rows = self.db.execute(select(path_cte).where(path_cte.c.current_claim_id == target_claim_id)).all()
        grouped: dict[str, list[GraphEdgeRead]] = defaultdict(list)
        for row in rows:
            grouped[row.path_key].append(
                GraphEdgeRead(
                    relationship_id=row.relationship_id,
                    from_claim_id=row.from_claim_id,
                    to_claim_id=row.to_claim_id,
                    relation_type=row.relation_type,
                    depth=row.depth,
                    relation_metadata=row.relation_metadata or {},
                )
            )
        ordered_paths = [edges for _, edges in sorted(grouped.items(), key=lambda item: len(item[1]))]
        return PathResponse(
            source_claim_id=source_claim_id,
            target_claim_id=target_claim_id,
            paths=ordered_paths,
        )
