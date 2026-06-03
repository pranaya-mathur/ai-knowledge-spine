from __future__ import annotations

from dataclasses import dataclass


LABEL_REQUIRED_INTENTS = {"dose", "line_of_therapy", "indication"}


@dataclass
class QueryIntent:
    intent: str
    label_required: bool


class QueryUnderstandingService:
    def classify(self, question: str) -> QueryIntent:
        lowered = question.lower()
        if any(term in lowered for term in ["dose", "dosing", "mg", "administration"]):
            return QueryIntent(intent="dose", label_required=True)
        if any(term in lowered for term in ["first-line", "later-line", "approved use", "indication", "boundary"]):
            return QueryIntent(intent="line_of_therapy", label_required=True)
        if any(term in lowered for term in ["biomarker", "egfr", "mutation"]):
            return QueryIntent(intent="biomarker", label_required=False)
        if any(term in lowered for term in ["risk", "warning", "toxicity", "safety", "ild"]):
            return QueryIntent(intent="safety", label_required=False)
        return QueryIntent(intent="general", label_required=False)
