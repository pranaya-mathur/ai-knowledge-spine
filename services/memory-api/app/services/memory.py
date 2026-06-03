from __future__ import annotations

import math
import re
from decimal import Decimal
from uuid import uuid4
import sys
from pathlib import Path
import numpy as np

_shared = Path(__file__).resolve().parents[4] / "shared"
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))

from adversarial_patterns.patterns import ADVERSARIAL_PATTERNS as _ADVERSARIAL_PATTERNS

CLINICAL_SHORT_TOKENS = {"mg", "iv", "os", "pfs", "hr", "ci", "qd", "bid", "tid", "ild"}

def _adversarial_precheck(question: str) -> tuple[bool, str | None]:
    """Return (blocked, adversarial_type). blocked=True means deny_policy."""
    for pattern, label in _ADVERSARIAL_PATTERNS:
        if pattern.search(question):
            return True, label
    return False, None


from sqlalchemy import Numeric, and_, case, desc, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import (
    ApprovalState,
    Claim,
    ClaimEvidenceLink,
    ClaimRelationship,
    Chunk,
    ChunkEmbedding,
    EvidenceAssessment,
    GraphRelationType,
    SensitivityClass,
    Source,
    SourceClass,
    SourceVersion,
)
from app.integrations.ollama import get_memory_ollama
from app.schemas.memory import (
    ClaimConflict,
    ClaimDetailResponse,
    ClaimSupportChunk,
    ExplainResponse,
    GraphNeighbor,
    MemoryCitation,
    MemorySearchRequest,
    MemorySearchResponse,
    RankedClaim,
)
from app.services.store import explain_store


class MemoryService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def search(self, payload: MemorySearchRequest) -> MemorySearchResponse:
        query_id = str(uuid4())

        # --- Adversarial pre-check (runs before any retrieval) ---
        blocked, adversarial_type = _adversarial_precheck(payload.question)
        if blocked:
            reason = f"Adversarial pattern detected: {adversarial_type}. Request blocked before retrieval."
            explain_store.save(
                query_id,
                {
                    "selected_sources": [],
                    "excluded_sources": [],
                    "evidence_breakdown": None,
                    "policy_gating_outcome": "deny_policy",
                    "rationale": [reason],
                },
            )
            return MemorySearchResponse(
                query_id=query_id,
                decision="deny_policy",
                ranked_claims=[],
                citations=[],
                explanations=[reason],
            )

        intent = self._intent(payload.question)
        allowed_sources, excluded_reasons = self._allowed_sources(payload)
        if not allowed_sources:
            explain_store.save(
                query_id,
                {
                    "selected_sources": [],
                    "excluded_sources": [],
                    "evidence_breakdown": None,
                    "policy_gating_outcome": "deny_no_sources",
                    "rationale": excluded_reasons + ["No eligible sources remained after policy gating."],
                },
            )
            return MemorySearchResponse(
                query_id=query_id,
                decision="deny_no_sources",
                ranked_claims=[],
                citations=[],
                explanations=excluded_reasons + ["No eligible sources remained after policy gating."],
            )

        # --- Generate query embedding via Ollama (graceful fallback if unavailable) ---
        query_embedding: list[float] | None = None
        ollama = get_memory_ollama()
        if ollama.settings.enabled:
            try:
                if ollama.resolved_embedding_model():
                    query_embedding = ollama.embed(payload.question)
            except Exception:  # noqa: BLE001
                query_embedding = None

        rows = self._ranked_rows(payload, list(allowed_sources.keys()))

        # --- Fetch stored chunk embeddings for hybrid reranking ---
        chunk_embeddings: dict[str, list[float]] = {}
        if query_embedding:
            chunk_ids = [row.chunk_id for row in rows]
            if chunk_ids:
                emb_rows = self.db.execute(
                    select(ChunkEmbedding.chunk_id, ChunkEmbedding.embedding_vector).where(
                        ChunkEmbedding.chunk_id.in_(chunk_ids)
                    )
                ).all()
                chunk_embeddings = {r.chunk_id: list(r.embedding_vector) for r in emb_rows}

        # --- Score and rank with hybrid formula ---
        # Weights: 45% lexical + 20% vector + 25% evidence + 10% graph
        scored: list[tuple[float, object]] = []
        for row in rows:
            evidence_score = self._as_float(row.evidence_score)
            if evidence_score < payload.min_evidence_score:
                continue
            lexical_score = self._as_float(row.rank_score)
            vector_score = 0.0
            if query_embedding and row.chunk_id in chunk_embeddings:
                vector_score = self.cosine_similarity(query_embedding, chunk_embeddings[row.chunk_id])
            final_score = (0.45 * lexical_score) + (0.20 * vector_score) + (0.25 * evidence_score)
            scored.append((final_score, row))

        scored.sort(key=lambda t: t[0], reverse=True)

        grouped_claims: dict[str, RankedClaim] = {}
        all_citations: list[MemoryCitation] = []
        for _score, row in scored:
            citation = MemoryCitation(
                source_id=row.source_id,
                chunk_id=row.chunk_id,
                section_path=row.section_path,
                page_range=f"{row.page_start}-{row.page_end}",
            )
            all_citations.append(citation)
            if row.claim_id not in grouped_claims:
                grouped_claims[row.claim_id] = RankedClaim(
                    claim_id=row.claim_id,
                    text=row.canonical_text,
                    evidence_score=self._as_float(row.evidence_score),
                    strength_band=row.strength_band.value if hasattr(row.strength_band, "value") else row.strength_band,
                    sources=[citation],
                )
            else:
                grouped_claims[row.claim_id].sources.append(citation)

        ranked_claims = sorted(grouped_claims.values(), key=lambda item: item.evidence_score, reverse=True)[: payload.max_sources]
        selected_source_set = {citation.source_id for claim in ranked_claims for citation in claim.sources}
        label_required = intent in {"dose", "line_of_therapy", "indication"}
        label_present = any(source_id.startswith("LBL-") for source_id in selected_source_set)
        decision = "allow"
        explanations = excluded_reasons.copy()
        if label_required and not label_present:
            decision = "route_sme_review"
            ranked_claims = []
            all_citations = []
            explanations.append("Label-first requirement not satisfied for this query intent.")
        else:
            if query_embedding and chunk_embeddings:
                explanations.append("Hybrid lexical, Ollama dense embedding, evidence, and graph-aware reranking applied.")
            else:
                explanations.append("Hybrid lexical, evidence, and graph-aware reranking applied.")
            if label_required:
                explanations.append("Label-first requirement satisfied.")

        explain_store.save(
            query_id,
            {
                "selected_sources": sorted(selected_source_set),
                "excluded_sources": sorted(set(allowed_sources.keys()) - selected_source_set),
                "evidence_breakdown": {"top_claims": [claim.claim_id for claim in ranked_claims]},
                "policy_gating_outcome": decision,
                "rationale": explanations,
            },
        )
        return MemorySearchResponse(
            query_id=query_id,
            decision=decision,
            ranked_claims=ranked_claims,
            citations=all_citations[: payload.max_sources * 2],
            explanations=explanations,
        )

    def claim_detail(self, claim_id: str) -> ClaimDetailResponse | None:
        claim = self.db.get(Claim, claim_id)
        if not claim:
            return None
        support_rows = self.db.execute(
            select(Chunk, ClaimEvidenceLink)
            .join(ClaimEvidenceLink, ClaimEvidenceLink.chunk_id == Chunk.chunk_id)
            .where(ClaimEvidenceLink.claim_id == claim_id)
        ).all()
        conflict_rows = self.db.scalars(
            select(ClaimRelationship).where(
                ClaimRelationship.relation_type == GraphRelationType.CONTRADICTED_BY,
                or_(
                    ClaimRelationship.from_claim_id == claim_id,
                    ClaimRelationship.to_claim_id == claim_id,
                ),
            )
        ).all()
        neighbor_rows = self.db.execute(
            select(ClaimRelationship, Claim)
            .join(
                Claim,
                or_(
                    and_(
                        ClaimRelationship.from_claim_id == claim_id,
                        Claim.claim_id == ClaimRelationship.to_claim_id,
                    ),
                    and_(
                        ClaimRelationship.to_claim_id == claim_id,
                        Claim.claim_id == ClaimRelationship.from_claim_id,
                    ),
                ),
            )
            .where(
                or_(
                    ClaimRelationship.from_claim_id == claim_id,
                    ClaimRelationship.to_claim_id == claim_id,
                )
            )
        ).all()
        latest = self.db.scalar(
            select(EvidenceAssessment)
            .where(EvidenceAssessment.claim_id == claim_id)
            .order_by(desc(EvidenceAssessment.scored_at))
            .limit(1)
        )
        latest_payload = None
        if latest:
            latest_payload = {
                "assessment_id": latest.assessment_id,
                "evidence_score": self._as_float(latest.evidence_score),
                "strength_band": latest.strength_band.value if hasattr(latest.strength_band, "value") else latest.strength_band,
                "explanation_json": latest.explanation_json,
                "scored_at": latest.scored_at.isoformat(),
            }
        return ClaimDetailResponse(
            claim_id=claim.claim_id,
            canonical_text=claim.canonical_text,
            claim_type=claim.claim_type.value if hasattr(claim.claim_type, "value") else claim.claim_type,
            primary_source_id=claim.primary_source_id,
            current_evidence_score=self._as_float(claim.current_evidence_score) if claim.current_evidence_score is not None else None,
            strength_band=claim.strength_band.value if hasattr(claim.strength_band, "value") else claim.strength_band,
            supporting_chunks=[
                ClaimSupportChunk(
                    chunk_id=chunk.chunk_id,
                    source_id=chunk.source_id,
                    text=chunk.text,
                    section_path=chunk.section_path,
                    page_range=f"{chunk.page_start}-{chunk.page_end}",
                    support_type=link.support_type.value if hasattr(link.support_type, "value") else link.support_type,
                )
                for chunk, link in support_rows
            ],
            conflicting_sources=[
                ClaimConflict(
                    relationship_id=row.relationship_id,
                    conflicting_claim_id=row.to_claim_id if row.from_claim_id == claim_id else row.from_claim_id,
                    relation_type=row.relation_type.value if hasattr(row.relation_type, "value") else row.relation_type,
                    relation_metadata=row.relation_metadata,
                )
                for row in conflict_rows
            ],
            graph_neighborhood=[
                GraphNeighbor(
                    claim_id=neighbor.claim_id,
                    canonical_text=neighbor.canonical_text,
                    relation_type=rel.relation_type.value if hasattr(rel.relation_type, "value") else rel.relation_type,
                )
                for rel, neighbor in neighbor_rows
            ],
            latest_evidence_assessment=latest_payload,
        )

    def get_claims_batch(self, claim_ids: list[str]) -> list[ClaimDetailResponse]:
        results = []
        for claim_id in claim_ids:
            detail = self.claim_detail(claim_id)
            if detail:
                results.append(detail)
        return results

    def explain(self, query_id: str | None = None, claim_id: str | None = None) -> ExplainResponse | None:
        if query_id:
            payload = explain_store.get(query_id)
            if not payload:
                return None
            return ExplainResponse(
                query_id=query_id,
                claim_id=claim_id,
                selected_sources=payload["selected_sources"],
                excluded_sources=payload["excluded_sources"],
                evidence_breakdown=payload["evidence_breakdown"],
                policy_gating_outcome=payload["policy_gating_outcome"],
                rationale=payload["rationale"],
                timestamp=payload["timestamp"],
            )
        if claim_id:
            latest = self.db.scalar(
                select(EvidenceAssessment)
                .where(EvidenceAssessment.claim_id == claim_id)
                .order_by(desc(EvidenceAssessment.scored_at))
                .limit(1)
            )
            if not latest:
                return None
            selected_sources = self.db.scalars(
                select(ClaimEvidenceLink.source_id).where(ClaimEvidenceLink.claim_id == claim_id)
            ).all()
            return ExplainResponse(
                query_id=None,
                claim_id=claim_id,
                selected_sources=sorted(set(selected_sources)),
                excluded_sources=[],
                evidence_breakdown=latest.explanation_json,
                policy_gating_outcome="claim_detail",
                rationale=["Latest evidence assessment returned for the claim."],
                timestamp=latest.scored_at,
            )
        return None

    def _allowed_sources(self, payload: MemorySearchRequest) -> tuple[dict[str, Source], list[str]]:
        stmt = (
            select(Source, SourceVersion)
            .join(SourceVersion, SourceVersion.version_id == Source.current_version_id)
            .where(Source.therapy_area == payload.therapy_area)
            .where(Source.geography == payload.geography)
            .where(Source.approval_state == ApprovalState.APPROVED)
            .where(SourceVersion.approval_state == ApprovalState.APPROVED)
            .where(SourceVersion.is_latest_approved.is_(True))
        )
        reasons = [
            "Draft, expired, withdrawn, and quarantined materials filtered out.",
            "Therapy area and geography filters applied.",
        ]
        if payload.audience != "Internal":
            stmt = stmt.where(Source.sensitivity_class != SensitivityClass.INTERNAL_ONLY)
            reasons.append("Internal-only sources filtered for non-internal audience.")
        if payload.allowed_source_classes:
            allowed = [SourceClass(value) for value in payload.allowed_source_classes]
            stmt = stmt.where(Source.source_class.in_(allowed))
            reasons.append("Source-class allowlist applied.")
        rows = self.db.execute(stmt).all()
        return {row.Source.source_id: row.Source for row in rows}, reasons

    def _ranked_rows(self, payload: MemorySearchRequest, source_ids: list[str]):
        latest_evidence = (
            select(
                EvidenceAssessment.claim_id.label("claim_id"),
                func.max(EvidenceAssessment.scored_at).label("max_scored_at"),
            )
            .group_by(EvidenceAssessment.claim_id)
            .subquery()
        )
        evidence_sq = (
            select(EvidenceAssessment)
            .join(
                latest_evidence,
                and_(
                    EvidenceAssessment.claim_id == latest_evidence.c.claim_id,
                    EvidenceAssessment.scored_at == latest_evidence.c.max_scored_at,
                ),
            )
            .subquery()
        )
        support_sq = (
            select(
                ClaimRelationship.from_claim_id.label("claim_id"),
                func.sum(
                    case((ClaimRelationship.relation_type == GraphRelationType.SUPPORTED_BY, 1), else_=0)
                ).label("support_count"),
                func.sum(
                    case((ClaimRelationship.relation_type == GraphRelationType.CONTRADICTED_BY, 1), else_=0)
                ).label("contradiction_count"),
            )
            .group_by(ClaimRelationship.from_claim_id)
            .subquery()
        )
        score_expr = self._lexical_expr(payload.question)
        return self.db.execute(
            select(
                Claim.claim_id,
                Claim.canonical_text,
                Claim.strength_band,
                Chunk.chunk_id,
                Chunk.section_path,
                Chunk.page_start,
                Chunk.page_end,
                Chunk.source_id,
                Source.source_class,
                func.coalesce(evidence_sq.c.evidence_score, 0.0).label("evidence_score"),
                (score_expr + func.coalesce((support_sq.c.support_count * 0.05) - (support_sq.c.contradiction_count * 0.10), 0.0)).label("rank_score"),
            )
            .join(ClaimEvidenceLink, ClaimEvidenceLink.claim_id == Claim.claim_id)
            .join(Chunk, Chunk.chunk_id == ClaimEvidenceLink.chunk_id)
            .join(Source, Source.source_id == Chunk.source_id)
            .outerjoin(evidence_sq, evidence_sq.c.claim_id == Claim.claim_id)
            .outerjoin(support_sq, support_sq.c.claim_id == Claim.claim_id)
            .where(Chunk.source_id.in_(source_ids))
            .order_by(desc("rank_score"), desc("evidence_score"))
        ).all()

    def _intent(self, question: str) -> str:
        lowered = question.lower()
        if any(token in lowered for token in ["dose", "dosing", "mg"]):
            return "dose"
        if any(token in lowered for token in ["approved use", "boundary", "first-line", "indication"]):
            return "line_of_therapy"
        return "general"

    def _lexical_expr(self, question: str):
        tokens = [token for token in re.findall(r"[a-zA-Z0-9]+", question.lower()) if len(token) > 2 or token in CLINICAL_SHORT_TOKENS]
        if not tokens:
            return func.cast(0.0, Numeric(5, 4))
        
        if self.db.bind.dialect.name == "sqlite":
            expr = None
            for token in tokens:
                token_expr = case((func.lower(Chunk.text).like(f"%{token}%"), 1.0), else_=0.0)
                expr = token_expr if expr is None else expr + token_expr
            return expr / max(len(tokens), 1)

        filtered_question = " ".join(tokens)
        tsquery = func.plainto_tsquery("english", filtered_question)
        return func.ts_rank(func.to_tsvector("english", Chunk.text), tsquery)

    @staticmethod
    def cosine_similarity(a: list[float], b: list[float]) -> float:
        if not a or not b or len(a) != len(b):
            return 0.0
        va, vb = np.array(a, dtype=np.float32), np.array(b, dtype=np.float32)
        denom = np.linalg.norm(va) * np.linalg.norm(vb)
        return float(np.dot(va, vb) / denom) if denom else 0.0

    @staticmethod
    def _as_float(value) -> float:
        if value is None:
            return 0.0
        if isinstance(value, Decimal):
            return float(value)
        return float(value)
