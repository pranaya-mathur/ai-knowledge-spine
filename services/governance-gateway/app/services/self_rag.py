from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

_shared = Path(__file__).resolve().parents[4] / "shared"
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))

from llm_protocol import GenerationLLM

from app.services.self_rag_heuristic import HeuristicSelfRagRefiner


# Allowlist for input values that may be injected into LLM prompts.
# Reject unknown values before they reach the prompt to prevent injection.
VALID_THERAPY_AREAS = {
    "NSCLC", "Breast Cancer", "CLL", "Melanoma", "RCC",
    "Prostate Cancer", "Ovarian Cancer", "AML", "DLBCL",
    "Head and Neck Cancer", "Bladder Cancer", "Gastric Cancer",
    "Hepatocellular Carcinoma", "Multiple Myeloma",
}
VALID_GEOGRAPHIES = {
    "EU / EMA", "US / FDA", "UK / MHRA", "JP / PMDA",
    "CN / NMPA", "Global",
}

SELF_RAG_SYSTEM = """You refine scientific retrieval queries for a governed pharma knowledge system.
Return JSON only with keys:
- refined_question (string)
- intent (one of: dose, line_of_therapy, safety, biomarker, general)
- rationale (array of short strings)
Do not answer the medical question."""


@dataclass
class RefinedQuery:
    original_question: str
    refined_question: str
    intent: str
    rationale: list[str]


class SelfRagRefiner:
    def __init__(self, llm: GenerationLLM, *, fallback_heuristics: bool = True) -> None:
        self.llm = llm
        self.heuristic = HeuristicSelfRagRefiner()
        self.fallback_heuristics = fallback_heuristics

    def refine(self, question: str, pass_index: int, therapy_area: str, geography: str) -> RefinedQuery:
        if therapy_area not in VALID_THERAPY_AREAS:
            raise ValueError(f"Unknown therapy_area: {therapy_area!r}")
        if geography not in VALID_GEOGRAPHIES:
            raise ValueError(f"Unknown geography: {geography!r}")
        if self.llm.generation_available:
            prompt = (
                f"Therapy area: {therapy_area}\n"
                f"Geography: {geography}\n"
                f"Pass index: {pass_index}\n"
                f"Original question: {question}\n"
                "Improve the question for retrieval of approved label/guideline sources."
            )
            try:
                payload = self.llm.generate_json(prompt, system=SELF_RAG_SYSTEM)
                refined = str(payload.get("refined_question", question)).strip() or question
                intent = str(payload.get("intent", "general")).strip() or self.heuristic.classify_intent(question)
                rationale = [str(item) for item in payload.get("rationale", [])]
                rationale.append(f"Self-RAG refinement via {self.llm.model_label}.")
                return RefinedQuery(
                    original_question=question,
                    refined_question=refined,
                    intent=intent,
                    rationale=rationale,
                )
            except Exception as exc:  # noqa: BLE001 - fallback path for runtime resilience
                if not self.fallback_heuristics:
                    raise
                fallback = self.heuristic.refine(question, pass_index)
                fallback.rationale.append(f"Self-RAG LLM failed; heuristic fallback used ({exc}).")
                return fallback

        if self.fallback_heuristics:
            return self.heuristic.refine(question, pass_index)

        return RefinedQuery(
            original_question=question,
            refined_question=question,
            intent="general",
            rationale=["Ollama disabled and heuristics disabled."],
        )
