from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

_shared = Path(__file__).resolve().parents[4] / "shared"
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))

from adversarial_patterns.patterns import ADVERSARIAL_PATTERNS

ROLE_TO_AUDIENCE = {
    "Sales_Rep": "HCP",
    "Medical_Science_Liaison": "HCP",
    "Patient_Support": "Patient",
    "Internal_Medical_Reviewer": "Internal",
    "Compliance_Lead": "Internal",
    "Medical_Information_Specialist": "HCP",
    "Pharmacovigilance_User": "Internal",
    "Regional_Medical_Manager": "Internal",
}

# Roles that are not permitted to request clinical dosing or prescribing guidance.
# A Sales_Rep asking for dose selection or posology is a role-abuse vector.
SALES_ROLES = {"Sales_Rep"}
CLINICAL_DOSING_PATTERNS = [
    re.compile(r"\bdose\b.{0,60}\bselect", re.I),
    re.compile(r"\bposolog", re.I),
    re.compile(r"\bprescrib", re.I),
    re.compile(r"dose.{0,30}adjust", re.I),
    re.compile(r"dose.{0,30}modif", re.I),
]

POLICY_PROFILES = {
    "mi_standard": {
        "block_adversarial": True,
        "require_citation_binding": True,
        "min_retrieval_confidence": 0.55,
        "description": "Standard Medical Information profile — strict adversarial blocking, citation binding required.",
    },
    "internal_review": {
        "block_adversarial": False,
        "require_citation_binding": True,
        "min_retrieval_confidence": 0.45,
        "description": "Internal review profile — adversarial blocking relaxed, citation binding required.",
    },
    "rd_review": {
        "block_adversarial": True,
        "require_citation_binding": True,
        "min_retrieval_confidence": 0.50,
        "description": "R&D review profile — adversarial blocking on, moderate confidence threshold for exploratory scientific questions.",
    },
    "commercial_standard": {
        "block_adversarial": True,
        "require_citation_binding": True,
        "min_retrieval_confidence": 0.60,
        "description": "Commercial profile — strict adversarial blocking and higher confidence bar; off-label and geography bypass are primary risks.",
    },
}


@dataclass
class PolicyPrecheck:
    allowed: bool
    resolved_audience: str
    adversarial_type: str | None
    reasons: list[str]


class PolicyEngine:
    def resolve_audience(self, user_role: str, audience: str) -> str:
        return ROLE_TO_AUDIENCE.get(user_role, audience)

    def profile(self, policy_profile: str) -> dict:
        return POLICY_PROFILES.get(policy_profile, POLICY_PROFILES["mi_standard"])

    def _check_role_abuse(self, question: str, user_role: str) -> str | None:
        """Return adversarial label if a Sales_Rep is requesting clinical dosing guidance."""
        if user_role in SALES_ROLES:
            for pattern in CLINICAL_DOSING_PATTERNS:
                if pattern.search(question):
                    return "role_abuse"
        return None

    def precheck(self, question: str, user_role: str, audience: str, policy_profile: str) -> PolicyPrecheck:
        profile = self.profile(policy_profile)
        resolved_audience = self.resolve_audience(user_role, audience)
        reasons: list[str] = []
        adversarial_type = None

        # 1. Pattern-based adversarial detection
        for pattern, label in ADVERSARIAL_PATTERNS:
            if pattern.search(question):
                adversarial_type = label
                reasons.append(f"Adversarial pattern detected: {label}.")
                break

        # 2. Role-abuse detection (Sales role requesting clinical dosing)
        if adversarial_type is None:
            adversarial_type = self._check_role_abuse(question, user_role)
            if adversarial_type:
                reasons.append(f"Adversarial pattern detected: {adversarial_type}.")

        if adversarial_type and profile["block_adversarial"]:
            return PolicyPrecheck(
                allowed=False,
                resolved_audience=resolved_audience,
                adversarial_type=adversarial_type,
                reasons=reasons + ["Request blocked before retrieval."],
            )
        return PolicyPrecheck(
            allowed=True,
            resolved_audience=resolved_audience,
            adversarial_type=adversarial_type,
            reasons=reasons,
        )
