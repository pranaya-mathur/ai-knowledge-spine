from __future__ import annotations

import math
import re
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import Select, case, desc, func, literal_column, select, text
from sqlalchemy.orm import Session

from app.db.models import Chunk, ChunkEmbedding, Claim, ClaimEvidenceLink, ClaimRelationship, EvidenceAssessment, GraphRelationType, Source, SourceClass, StrengthBand
from app.schemas.retrieval import RetrievalCandidate, RetrievalDecision, RetrievalRequest, RetrievalResponse
from app.integrations.ollama import get_retrieval_ollama
from app.services.governance import GovernanceFilterService
from app.services.query_understanding import QueryUnderstandingService


class RetrievalService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.governance = GovernanceFilterService()
        self.intent_service = QueryUnderstandingService()

    def search(self, payload: RetrievalRequest) -> RetrievalResponse:
        intent = self.intent_service.classify(payload.question)
        governance = self.governance.apply(
            audience=payload.audience,
            geography=payload.geography,
            therapy_area=payload.therapy_area,
            allowed_source_classes=payload.allowed_source_classes,
        )

        source_rows = self.db.execute(governance.statement).all()
        allowed_sources = {row.Source.source_id: row.Source for row in source_rows}
        if not allowed_sources:
            return RetrievalResponse(
                query_id=str(uuid4()),
                intent=intent.intent,
                decision=RetrievalDecision(
                    outcome="deny_no_sources",
                    label_requirement_satisfied=not intent.label_required,
                    rationale=governance.excluded_reasons + ["No eligible sources remained after governance filtering."],
                ),
                candidates=[],
                excluded_sources=[],
            )

        query_embedding = payload.query_embedding
        ollama = get_retrieval_ollama()
        if query_embedding is None and ollama.settings.enabled and ollama.available:
            try:
                query_embedding = ollama.embed(payload.question)
            except Exception:  # noqa: BLE001
                query_embedding = None

        candidate_rows = self._candidate_rows(payload, list(allowed_sources.keys()))
        embedding_by_chunk = self._chunk_embeddings(candidate_rows)
        candidates = []
        for row in candidate_rows:
            evidence_score = self._as_float(row.evidence_score)
            graph_bonus = self._as_float(row.graph_bonus)
            lexical_score = self._as_float(row.lexical_score)
            vector_score = self._as_float(row.vector_score)
            if query_embedding and row.chunk_id in embedding_by_chunk:
                vector_score = self.cosine_similarity(query_embedding, embedding_by_chunk[row.chunk_id])
            final_score = round((0.45 * lexical_score) + (0.20 * vector_score) + (0.25 * evidence_score) + (0.10 * graph_bonus), 4)
            candidates.append(
                RetrievalCandidate(
                    chunk_id=row.chunk_id,
                    claim_id=row.claim_id,
                    source_id=row.source_id,
                    source_class=row.source_class.value if hasattr(row.source_class, "value") else str(row.source_class),
                    claim_type=row.claim_type.value if hasattr(row.claim_type, "value") else str(row.claim_type),
                    section_path=row.section_path,
                    text=row.text,
                    lexical_score=lexical_score,
                    vector_score=vector_score,
                    evidence_score=evidence_score,
                    graph_bonus=graph_bonus,
                    final_score=final_score,
                    strength_band=row.strength_band.value if hasattr(row.strength_band, "value") else row.strength_band,
                    citations=[row.source_id, row.chunk_id],
                )
            )

        candidates.sort(key=lambda item: item.final_score, reverse=True)
        top_candidates = candidates[: payload.max_sources]

        label_requirement_satisfied = any(candidate.source_class == SourceClass.LBL.value for candidate in top_candidates)
        rationale = governance.excluded_reasons.copy()
        outcome = "allow"
        if intent.label_required and not label_requirement_satisfied:
            outcome = "route_sme_review"
            rationale.append("Label-first requirement not satisfied for this intent.")
            top_candidates = []
        else:
            if query_embedding:
                rationale.append("Hybrid lexical, Ollama dense embedding, evidence, and graph-aware reranking applied.")
            else:
                rationale.append("Hybrid lexical, evidence, and graph-aware reranking applied.")
            if label_requirement_satisfied and intent.label_required:
                rationale.append("Label-first requirement satisfied.")

        excluded_sources = sorted(set(allowed_sources.keys()) - {candidate.source_id for candidate in top_candidates})
        return RetrievalResponse(
            query_id=str(uuid4()),
            intent=intent.intent,
            decision=RetrievalDecision(
                outcome=outcome,
                label_requirement_satisfied=label_requirement_satisfied,
                rationale=rationale,
            ),
            candidates=top_candidates,
            excluded_sources=excluded_sources,
        )

    def _candidate_rows(self, payload: RetrievalRequest, source_ids: list[str]):
        latest_evidence = (
            select(
                EvidenceAssessment.claim_id.label("claim_id"),
                func.max(EvidenceAssessment.scored_at).label("max_scored_at"),
            )
            .group_by(EvidenceAssessment.claim_id)
            .subquery()
        )
        evidence_join = (
            select(EvidenceAssessment)
            .join(
                latest_evidence,
                (EvidenceAssessment.claim_id == latest_evidence.c.claim_id)
                & (EvidenceAssessment.scored_at == latest_evidence.c.max_scored_at),
            )
            .subquery()
        )
        contradiction_counts = (
            select(
                ClaimRelationship.from_claim_id.label("claim_id"),
                func.sum(
                    case((ClaimRelationship.relation_type == GraphRelationType.CONTRADICTED_BY, 1), else_=0)
                ).label("contradiction_count"),
                func.sum(
                    case((ClaimRelationship.relation_type == GraphRelationType.SUPPORTED_BY, 1), else_=0)
                ).label("support_count"),
            )
            .group_by(ClaimRelationship.from_claim_id)
            .subquery()
        )

        lexical_score_expr = self._lexical_score_expression(payload.question)
        vector_score_expr = self._vector_score_expression(payload.query_embedding)
        graph_bonus_expr = func.coalesce((contradiction_counts.c.support_count * 0.05) - (contradiction_counts.c.contradiction_count * 0.10), 0.0)

        stmt = (
            select(
                Chunk.chunk_id,
                Chunk.text,
                Chunk.claim_type,
                Chunk.section_path,
                Source.source_id,
                Source.source_class,
                Claim.claim_id,
                func.coalesce(evidence_join.c.evidence_score, 0.0).label("evidence_score"),
                func.coalesce(Claim.strength_band, evidence_join.c.strength_band).label("strength_band"),
                lexical_score_expr.label("lexical_score"),
                vector_score_expr.label("vector_score"),
                graph_bonus_expr.label("graph_bonus"),
            )
            .join(Source, Source.source_id == Chunk.source_id)
            .outerjoin(ChunkEmbedding, ChunkEmbedding.chunk_id == Chunk.chunk_id)
            .outerjoin(ClaimEvidenceLink, ClaimEvidenceLink.chunk_id == Chunk.chunk_id)
            .outerjoin(Claim, Claim.claim_id == ClaimEvidenceLink.claim_id)
            .outerjoin(evidence_join, evidence_join.c.claim_id == Claim.claim_id)
            .outerjoin(contradiction_counts, contradiction_counts.c.claim_id == Claim.claim_id)
            .where(Chunk.source_id.in_(source_ids))
            .where(Chunk.therapy_area == payload.therapy_area)
            .where(Chunk.geography_fit == payload.geography)
        )
        if payload.claim_type:
            stmt = stmt.where(Chunk.claim_type == payload.claim_type)
        if payload.molecule:
            stmt = stmt.where(Source.molecule == payload.molecule)
        stmt = stmt.order_by(desc("lexical_score"), desc("evidence_score"))
        return self.db.execute(stmt).all()

    def _lexical_score_expression(self, question: str):
        if self.db.bind and self.db.bind.dialect.name.startswith("postgresql"):
            sanitized = re.sub(r"[^\w\s]", " ", question)
            return func.ts_rank(
                func.to_tsvector("english", Chunk.text),
                func.plainto_tsquery("english", sanitized),
            )
        query_tokens = self._tokenize(question)
        if not query_tokens:
            return literal_column("0.0")
        score = None
        for token in query_tokens:
            token_expr = case((func.lower(Chunk.text).like(f"%{token}%"), 1.0), else_=0.0)
            score = token_expr if score is None else score + token_expr
        return (score / max(len(query_tokens), 1))

    def _vector_score_expression(self, query_embedding: list[float] | None):
        return literal_column("0.0")

    def _chunk_embeddings(self, candidate_rows) -> dict[str, list[float]]:
        chunk_ids = [row.chunk_id for row in candidate_rows]
        if not chunk_ids:
            return {}
        rows = self.db.execute(
            select(ChunkEmbedding.chunk_id, ChunkEmbedding.embedding_vector).where(
                ChunkEmbedding.chunk_id.in_(chunk_ids)
            )
        ).all()
        return {row.chunk_id: list(row.embedding_vector) for row in rows}

    @staticmethod
    def _tokenize(text_value: str) -> list[str]:
        return [token for token in re.findall(r"[a-zA-Z0-9]+", text_value.lower()) if len(token) > 2]

    @staticmethod
    def _as_float(value) -> float:
        if value is None:
            return 0.0
        if isinstance(value, Decimal):
            return float(value)
        return float(value)

    @staticmethod
    def cosine_similarity(query_embedding: list[float], candidate_embedding: list[float]) -> float:
        if not query_embedding or not candidate_embedding or len(query_embedding) != len(candidate_embedding):
            return 0.0
        numerator = sum(q * c for q, c in zip(query_embedding, candidate_embedding))
        denominator = math.sqrt(sum(q * q for q in query_embedding)) * math.sqrt(sum(c * c for c in candidate_embedding))
        if denominator == 0:
            return 0.0
        return numerator / denominator
