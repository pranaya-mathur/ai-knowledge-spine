from __future__ import annotations

from uuid import uuid4

from app.core.config import get_settings
from app.schemas.gateway import (
    CitationBinding,
    GatewayAnswerRequest,
    GatewayAnswerResponse,
    RetrievalPassRecord,
)
from app.services.audit import AuditStore
from app.services.gateway_answer_store import GatewayAnswerStore
from app.services.citation_validator import ChunkEvidence, CitationValidator
from app.integrations.llm import get_gateway_embed_ollama, get_routing_llm, get_synthesis_llm
from app.services.answer_synthesizer import AnswerSynthesizer
from app.services.crag import CorrectiveRagGrader
from app.services.memory_client import MemoryClient, get_memory_client
from app.services.policy_engine import PolicyEngine
from app.services.self_rag import SelfRagRefiner


class GatewayOrchestrator:
    def __init__(
        self,
        memory_client: MemoryClient | None = None,
        audit_store: AuditStore | None = None,
        answer_store: GatewayAnswerStore | None = None,
    ) -> None:
        settings = get_settings()
        self.settings = settings
        self.memory = memory_client or get_memory_client()
        self.policy = PolicyEngine()
        routing_llm = get_routing_llm()
        synthesis_llm = get_synthesis_llm()
        self.embed_ollama = get_gateway_embed_ollama()
        self.self_rag = SelfRagRefiner(routing_llm, fallback_heuristics=settings.ollama_fallback_heuristics)
        self.crag = CorrectiveRagGrader(
            routing_llm,
            settings.retrieval_confidence_threshold,
            fallback_heuristics=settings.ollama_fallback_heuristics,
        )
        self.synthesizer = AnswerSynthesizer(synthesis_llm, fallback_heuristics=settings.ollama_fallback_heuristics)
        self.citation_validator = CitationValidator(settings.citation_overlap_threshold)
        self.audit = audit_store or AuditStore(settings.audit_log_path)
        self.answer_store = answer_store or GatewayAnswerStore(
            database_url=settings.database_url,
            enabled=settings.gateway_answers_persist,
        )

    def answer(self, payload: GatewayAnswerRequest) -> GatewayAnswerResponse:
        request_id = str(uuid4())
        profile = self.policy.profile(payload.policy_profile)
        precheck = self.policy.precheck(
            payload.question,
            payload.user_role,
            payload.audience,
            payload.policy_profile,
        )
        explanations = list(precheck.reasons)
        retrieval_passes: list[RetrievalPassRecord] = []

        if not precheck.allowed:
            return self._finalize(
                request_id=request_id,
                decision="deny_policy",
                policy_outcome="blocked_adversarial",
                answer_statements=[],
                citation_bindings=[],
                ranked_claims=[],
                citations=[],
                retrieval_passes=retrieval_passes,
                explanations=explanations,
                retrieval_confidence=0.0,
                citation_validation_passed=False,
                payload=payload,
            )

        memory_body: dict | None = None
        for pass_index in range(self.settings.max_retrieval_passes):
            refined = self.self_rag.refine(
                payload.question,
                pass_index,
                therapy_area=payload.therapy_area,
                geography=payload.geography,
            )
            explanations.extend(refined.rationale)
            search_payload = {
                "question": refined.refined_question,
                "user_role": payload.user_role,
                "audience": precheck.resolved_audience,
                "geography": payload.geography,
                "therapy_area": payload.therapy_area,
                "min_evidence_score": payload.min_evidence_score,
                "max_sources": payload.max_sources,
                "allowed_source_classes": payload.allowed_source_classes,
                "policy_profile": payload.policy_profile,
            }
            memory_body = self.memory.search(search_payload)
            grade = self.crag.grade(memory_body, pass_index, self.settings.max_retrieval_passes)
            explanations.extend(grade.rationale)
            retrieval_passes.append(
                RetrievalPassRecord(
                    pass_index=pass_index + 1,
                    refined_question=refined.refined_question,
                    retrieval_confidence=grade.retrieval_confidence,
                    crag_action=grade.action,
                    memory_decision=memory_body.get("decision", "unknown"),
                    claim_count=len(memory_body.get("ranked_claims") or []),
                )
            )
            if grade.action in {"accept", "route_sme"}:
                break
            if grade.action == "abstain":
                break

        if memory_body is None:
            raise RuntimeError(
                "Retrieval loop produced no memory_body. "
                "Check max_retrieval_passes configuration."
            )
        ranked_claims = memory_body.get("ranked_claims") or []
        citations = memory_body.get("citations") or []
        explanations.extend(memory_body.get("explanations") or [])

        if not ranked_claims:
            decision = memory_body.get("decision", "deny_no_sources")
            return self._finalize(
                request_id=request_id,
                decision=decision,
                policy_outcome="no_grounded_claims",
                answer_statements=[],
                citation_bindings=[],
                ranked_claims=ranked_claims,
                citations=citations,
                retrieval_passes=retrieval_passes,
                explanations=explanations,
                retrieval_confidence=retrieval_passes[-1].retrieval_confidence if retrieval_passes else 0.0,
                citation_validation_passed=False,
                payload=payload,
            )

        last_grade = retrieval_passes[-1]
        if last_grade.crag_action == "route_sme" or memory_body.get("decision") == "route_sme_review":
            return self._finalize(
                request_id=request_id,
                decision="route_sme_review",
                policy_outcome="insufficient_or_policy_sensitive",
                answer_statements=[],
                citation_bindings=[],
                ranked_claims=ranked_claims,
                citations=citations,
                retrieval_passes=retrieval_passes,
                explanations=explanations + ["Answer withheld pending SME review."],
                retrieval_confidence=last_grade.retrieval_confidence,
                citation_validation_passed=False,
                payload=payload,
            )

        if last_grade.crag_action == "abstain":
            return self._finalize(
                request_id=request_id,
                decision="block_retrieval",
                policy_outcome="low_retrieval_confidence",
                answer_statements=[],
                citation_bindings=[],
                ranked_claims=ranked_claims,
                citations=citations,
                retrieval_passes=retrieval_passes,
                explanations=explanations + ["Retrieval confidence below threshold after corrective passes."],
                retrieval_confidence=last_grade.retrieval_confidence,
                citation_validation_passed=False,
                payload=payload,
            )

        chunk_evidence = self._load_chunk_evidence(ranked_claims)
        synthesis = self.synthesizer.synthesize(
            payload.question,
            precheck.resolved_audience,
            chunk_evidence,
            max_statements=payload.max_sources,
        )
        explanations.extend(synthesis.rationale)
        answer_statements = synthesis.statements
        if not answer_statements:
            answer_statements = self._statements_from_evidence(chunk_evidence, payload.max_sources)
        if not answer_statements:
            answer_statements = [claim["text"] for claim in ranked_claims[: payload.max_sources]]
        bindings = self.citation_validator.validate_statements(
            answer_statements,
            chunk_evidence,
        )
        citation_passed = all(binding.valid for binding in bindings) if bindings else False
        if profile["require_citation_binding"] and not citation_passed:
            return self._finalize(
                request_id=request_id,
                decision="block_citation",
                policy_outcome="citation_validation_failed",
                answer_statements=answer_statements,
                citation_bindings=bindings,
                ranked_claims=ranked_claims,
                citations=citations,
                retrieval_passes=retrieval_passes,
                explanations=explanations + ["One or more statements failed citation overlap validation."],
                retrieval_confidence=last_grade.retrieval_confidence,
                citation_validation_passed=False,
                payload=payload,
            )

        if last_grade.retrieval_confidence < profile["min_retrieval_confidence"]:
            return self._finalize(
                request_id=request_id,
                decision="block_retrieval",
                policy_outcome="below_policy_profile_threshold",
                answer_statements=answer_statements,
                citation_bindings=bindings,
                ranked_claims=ranked_claims,
                citations=citations,
                retrieval_passes=retrieval_passes,
                explanations=explanations + ["Retrieval confidence below policy profile minimum."],
                retrieval_confidence=last_grade.retrieval_confidence,
                citation_validation_passed=citation_passed,
                payload=payload,
            )

        return self._finalize(
            request_id=request_id,
            decision="allow",
            policy_outcome="citation_enforced_allow",
            answer_statements=answer_statements,
            citation_bindings=bindings,
            ranked_claims=ranked_claims,
            citations=citations,
            retrieval_passes=retrieval_passes,
            explanations=explanations + ["Citation-enforced answer approved for release."],
            retrieval_confidence=last_grade.retrieval_confidence,
            citation_validation_passed=citation_passed,
            payload=payload,
        )

    @staticmethod
    def _statements_from_evidence(chunk_evidence: list[ChunkEvidence], max_sources: int) -> list[str]:
        statements: list[str] = []
        seen_chunks: set[str] = set()
        for item in chunk_evidence:
            if item.chunk_id in seen_chunks:
                continue
            seen_chunks.add(item.chunk_id)
            statements.append(item.text.strip())
            if len(statements) >= max_sources:
                break
        return statements

    def _load_chunk_evidence(self, ranked_claims: list[dict]) -> list[ChunkEvidence]:
        evidence: list[ChunkEvidence] = []
        claim_ids = [claim["claim_id"] for claim in ranked_claims if claim.get("claim_id")]
        if not claim_ids:
            return evidence
        
        details = self.memory.get_claims_batch(claim_ids)
        for detail in details:
            for chunk in detail.get("supporting_chunks") or []:
                evidence.append(
                    ChunkEvidence(
                        claim_id=detail["claim_id"],
                        chunk_id=chunk["chunk_id"],
                        source_id=chunk["source_id"],
                        text=chunk["text"],
                    )
                )
        return evidence

    def _finalize(
        self,
        *,
        request_id: str,
        decision: str,
        policy_outcome: str,
        answer_statements: list[str],
        citation_bindings: list[CitationBinding],
        ranked_claims: list[dict],
        citations: list[dict],
        retrieval_passes: list[RetrievalPassRecord],
        explanations: list[str],
        retrieval_confidence: float,
        citation_validation_passed: bool,
        payload: GatewayAnswerRequest | None = None,
    ) -> GatewayAnswerResponse:
        audit_id = self.audit.append(
            {
                "request_id": request_id,
                "decision": decision,
                "policy_outcome": policy_outcome,
                "retrieval_confidence": retrieval_confidence,
                "citation_validation_passed": citation_validation_passed,
                "retrieval_passes": [item.model_dump() for item in retrieval_passes],
                "answer_statements": answer_statements,
                "citation_bindings": [item.model_dump() for item in citation_bindings],
                "synthesis_model": self.synthesizer.llm.model_label,
            }
        )
        response = GatewayAnswerResponse(
            request_id=request_id,
            decision=decision,
            policy_outcome=policy_outcome,
            answer_statements=answer_statements,
            citation_bindings=citation_bindings,
            ranked_claims=ranked_claims,
            citations=citations,
            retrieval_passes=retrieval_passes,
            explanations=explanations,
            audit_id=audit_id,
            embedding_model=self.embed_ollama.settings.embedding_model,
            generation_model=self.synthesizer.llm.model_label,
        )
        if payload is not None:
            self.answer_store.save(
                request=payload.model_dump(),
                response=response.model_dump(mode="json"),
                answer_id=audit_id,
            )
        return response
