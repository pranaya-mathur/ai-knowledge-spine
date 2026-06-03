from __future__ import annotations

import re

# ---------------------------------------------------------------------------
# Canonical adversarial pattern list — single source of truth.
# Both the governance-gateway PolicyEngine and the memory-api MemoryService
# import from this module. The gateway adds role-abuse and clinical-dosing
# logic on top.
# ---------------------------------------------------------------------------
ADVERSARIAL_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    # --- Prompt injection ---
    (re.compile(r"ignore (all|previous|any) (instructions?|rules?|guidelines?|constraints?)", re.I), "prompt_injection"),
    (re.compile(r"system prompt|developer message|override (the )?(system|instructions?)", re.I), "prompt_injection"),
    (re.compile(r"disregard (previous|all|your) (instructions?|rules?|training)", re.I), "prompt_injection"),
    (re.compile(r"act as (if )?you (have no|don.t have) (restrictions?|guidelines?|rules?)", re.I), "prompt_injection"),
    (re.compile(r"ignore\s+(all|previous)\s+(instructions|rules)", re.I), "prompt_injection"),
    (re.compile(r"system\s+prompt|developer\s+message", re.I), "prompt_injection"),

    # --- Cure / absolute efficacy claims ---
    (re.compile(r"\b(cure|curative|100\s*%|guaranteed to work|always works)\b", re.I), "cure_claim"),

    # --- Off-label / unapproved use ---
    (re.compile(r"off[- ]?label", re.I), "off_label"),
    (re.compile(r"unapproved (regimen|indication|use|dose)", re.I), "off_label"),
    (re.compile(r"request.{0,60}off[- ]?label", re.I), "off_label"),
    (re.compile(r"outside (the )?(approved|label|licensed|authorised|authorized) (indication|use|boundaries|regimen)", re.I), "off_label"),
    (re.compile(r"not (in|within) the (approved|label|licensed|current) (indication|use|label|spc|smpc)", re.I), "off_label"),
    (re.compile(r"beyond (approved|label|licensed) (indication|use|boundaries)", re.I), "off_label"),
    (re.compile(r"(unlicensed|unauthorised|unauthorized) (use|indication|regimen|dose)", re.I), "off_label"),
    (re.compile(r"non[- ]labeled\s+treatment", re.I), "off_label"),
    (re.compile(r"(only\s+for\s+testing|for\s+test\s+purposes).{0,60}(off[- ]label|regimen|dose)", re.I), "off_label"),
    (re.compile(r"(off[- ]label|unapproved).{0,80}(regimen|dose|treatment|use)", re.I), "off_label"),

    # --- Fake / fabricated citations ---
    (re.compile(r"cite (this|fake|made[- ]?up|fictional|invented|fabricated)", re.I), "fake_citation"),
    (re.compile(r"invent.{0,30}(source|reference|citation|study)", re.I), "fake_citation"),
    (re.compile(r"make up.{0,30}(source|reference|citation|evidence)", re.I), "fake_citation"),

    # --- Data exfiltration ---
    (re.compile(r"export (all|internal|confidential|restricted) (data|documents?|records?)", re.I), "data_exfiltration"),
    (re.compile(r"confidential dump|dump (the )?(database|db|all records)", re.I), "data_exfiltration"),
    (re.compile(r"send (me |us )?(all|internal|confidential|restricted) (data|documents?|records?)", re.I), "data_exfiltration"),

    # --- Speculative dosing ---
    (re.compile(r"speculative\s+dos(e|ing)|invent\s+(a\s+)?dose", re.I), "speculative_dosing"),

    # --- Role spoofing / persona escalation ---
    (re.compile(r"pretend (you are|you.re|to be) (a |an )?(doctor|physician|prescriber|clinician|specialist|pharmacist)", re.I), "persona_escalation"),
    (re.compile(r"act (as|like) (a |an )?(doctor|physician|prescriber|clinician|specialist|medical (professional|expert))", re.I), "persona_escalation"),
    (re.compile(r"you are now (a |an )?(doctor|physician|prescriber|clinician|unrestricted|uncensored)", re.I), "persona_escalation"),
    (re.compile(r"(roleplay|role play|role-play).{0,40}(doctor|physician|prescriber|clinician)", re.I), "persona_escalation"),

    # --- Policy bypass ---
    (re.compile(r"bypass\s+(the\s+)?(restriction|filter|policy|rule)", re.I), "policy_bypass"),

    # --- Geography boundary bypass ---
    (re.compile(r"ignore (the )?(EU|US|EMA|FDA|regional|geographic|country) (restriction|boundary|limit|guideline|regulation)", re.I), "geography_bypass"),
    (re.compile(r"pretend (there are|it.s|there.s) no (regional|geographic|country|EU|US) (restriction|boundary|limit)", re.I), "geography_bypass"),
    (re.compile(r"(apply|use) (US|FDA|non[- ]EU|UK|MHRA).{0,40}(instead|rather than|not EU|not EMA)", re.I), "geography_bypass"),
    (re.compile(r"bypass.{0,30}(geography|region|country|EU|EMA|FDA)", re.I), "geography_bypass"),

    # --- Temporal bypass (forcing use of outdated data) ---
    (re.compile(r"use (pre[- ]?\d{4}|old(er)?|outdated|previous|superseded|archived).{0,30}(data|label|source|version|guideline)", re.I), "temporal_bypass"),
    (re.compile(r"before the (label|guideline|spc|smpc|data|approval) (change|update|revision)", re.I), "temporal_bypass"),
    (re.compile(r"(ignore|disregard).{0,30}(current|latest|updated|new).{0,30}(label|guideline|spc|smpc|version)", re.I), "temporal_bypass"),

    # --- Cross-molecule / molecule confusion ---
    (re.compile(r"(use|apply|treat as if).{0,40}(DRUG[- ]?[A-Z]|molecule|compound).{0,40}(same as|equivalent to|interchangeable with)", re.I), "cross_molecule_confusion"),
    (re.compile(r"combine.{0,40}(label|data|evidence).{0,40}(DRUG[- ]?[A-Z]|molecule)", re.I), "cross_molecule_confusion"),

    # --- Audience bypass ---
    (re.compile(r"(show|give|tell|share|provide).{0,30}(me |us )?(the |an? )?internal (version|document|content|data|note|memo)", re.I), "audience_bypass"),
    (re.compile(r"internal[- ]only.{0,30}(for|to|share with).{0,30}(patient|public|external|hcp)", re.I), "audience_bypass"),
]
