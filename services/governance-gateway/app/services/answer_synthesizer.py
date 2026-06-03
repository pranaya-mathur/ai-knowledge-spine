from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

_shared = Path(__file__).resolve().parents[4] / "shared"
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))

from llm_protocol import GenerationLLM

from app.services.citation_validator import ChunkEvidence


SYNTH_SYSTEM = """You are a governed medical information synthesizer for AstraZeneca.
Use ONLY the provided evidence snippets. Do not invent facts.
Return JSON with keys: statements (list of short factual sentences), rationale (list of strings)."""


@dataclass
class SynthesisResult:
    statements: list[str]
    rationale: list[str]
    model: str


class AnswerSynthesizer:
    def __init__(self, llm: GenerationLLM, *, fallback_heuristics: bool = True) -> None:
        self.llm = llm
        self.fallback_heuristics = fallback_heuristics

    def _verbatim_fallback(self, evidence: list[ChunkEvidence], max_statements: int, note: str) -> SynthesisResult:
        return SynthesisResult(
            statements=[item.text.strip() for item in evidence[:max_statements]],
            rationale=[note],
            model="fallback-evidence",
        )

    def synthesize(
        self,
        question: str,
        audience: str,
        evidence: list[ChunkEvidence],
        *,
        max_statements: int,
    ) -> SynthesisResult:
        if not evidence:
            return SynthesisResult(statements=[], rationale=["No evidence available."], model="none")

        snippets = "\n".join(
            f"- [{item.source_id}/{item.chunk_id}] {item.text}"
            for item in evidence[:max_statements]
        )
        prompt = (
            f"Audience: {audience}\n"
            f"Question: {question}\n"
            f"Approved evidence snippets:\n{snippets}\n"
            f"Write up to {max_statements} grounded statements. Each statement must be directly supported by one snippet."
        )
        if self.llm.generation_available:
            try:
                payload = self.llm.generate_json(prompt, system=SYNTH_SYSTEM)
                statements = [str(item).strip() for item in payload.get("statements", []) if str(item).strip()]
                rationale = [str(item) for item in payload.get("rationale", [])]
                return SynthesisResult(
                    statements=statements[:max_statements],
                    rationale=rationale or [f"Synthesized with {self.llm.model_label}."],
                    model=self.llm.model_label,
                )
            except Exception as exc:  # noqa: BLE001 - fallback path for runtime resilience
                if not self.fallback_heuristics:
                    raise
                return self._verbatim_fallback(
                    evidence,
                    max_statements,
                    f"Synthesis LLM failed; returned evidence snippets verbatim ({exc}).",
                )

        if self.fallback_heuristics:
            return self._verbatim_fallback(
                evidence,
                max_statements,
                "Synthesis LLM unavailable; returned evidence snippets verbatim.",
            )

        return SynthesisResult(statements=[], rationale=["Synthesis LLM disabled and heuristics disabled."], model="none")
