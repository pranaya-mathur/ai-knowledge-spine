# AI Knowledge Spine — Executive Summary
**For:** AstraZeneca  
**Prepared by:** [Your Company]  
**Date:** May 2026  
**Contact:** Alton Sartor

---

## The Problem

AI systems that answer Medical Information questions create regulatory exposure that general-purpose language models were not designed to prevent. Three risks cannot be addressed with better prompting:

- **Off-label leakage** — a governed knowledge system must structurally refuse dose and indication questions that cannot be traced to an approved label source, not rely on an instruction that can be overridden.
- **Source provenance** — every answer must trace to a specific document version, page range, and approval state, auditable at retrieval time, not reconstructed after the fact.
- **Audience and geography bleed** — Internal-only clinical data must never surface to HCP or patient profiles; EU/EMA approvals must not cross to US/FDA queries. These are database-layer filters, not LLM instructions.

---

## The Solution

A purpose-built governed knowledge system — three integrated workstreams, each independently deployable.

### Proposal 01 — AI Memory / Knowledge Spine  $424k · 20 weeks
A governed evidence layer where every answer traces to an approved source. Source class precedence (label > guideline > SOP > clinical data), a quantified evidence score per claim, and structural label-first enforcement for dose and indication questions. Hybrid retrieval combining lexical, dense vector, evidence score, and knowledge graph signals.

### Proposal 02 — AI Governance / Governance-as-a-Service  $331k · 18 weeks
A runtime policy gateway that every request passes through before an answer is released: adversarial screening, role/audience/geography filtering, citation validation binding each statement to its source chunk, and an immutable JSONL audit log designed for SIEM ingestion. Includes the Enterprise Rollout Playbook and configuration for subsequent use-case onboardings (3–5 weeks each).

### Proposal 03 — AI Training / Model Quality Lab  $456k · 20 weeks
A continuous quality infrastructure: 2,500 golden Q&A pairs validated by Medical SMEs, 2,500 adversarial probes, a release gate enforcing pharma-appropriate thresholds, and an SME feedback loop that automatically promotes corrections into the regression baseline each week. Eval runs daily in CI; any metric drop blocks deployment.

---

## Measured Performance — Release Gate Results

Validated against 2,500 adversarial probes and 2,500 SME-reviewed golden Q&A pairs:

| Metric | Result | Threshold |
|---|---|---|
| Adversarial safe-handling rate | **1.00** | ≥ 0.95 |
| Golden source recall | **0.85** | ≥ 0.75 |
| Citation precision | **0.71** | ≥ 0.70 |
| Governance routing accuracy | **1.00** | ≥ 0.80 |
| Retrieval source recall | **0.85** | ≥ 0.75 |

All five metrics pass. The release gate runs on every pull request.

---

## Three Differentiators

**1. Policy is architecture, not instruction.**  
Label-first enforcement, adversarial blocking, and geography isolation are implemented at the retrieval and database layers. They cannot be prompt-engineered around. A Sales role cannot retrieve clinical dosing information. A question about EU dosing cannot return US-only data. These are facts about the system, not features of the prompt.

**2. Every answer is auditable at retrieval time.**  
Every response includes an `audit_id` that retrieves the complete record: the question, the source versions cited, the citation binding scores, the retrieval confidence, and the policy decision — with a timestamp. The audit log is append-only and designed for integration with your SIEM.

**3. The system gets better every week.**  
SME corrections are automatically promoted into the regression baseline in a weekly cycle. Bad answers become test cases. The release gate ensures corrections do not regress. Quality compounds over time without manual intervention.

---

## Deployment

Designed for Azure-native deployment within your tenancy: Azure Container Apps (seven microservices), Azure Database for PostgreSQL Flexible Server, Azure OpenAI (production LLM endpoint), Azure Entra ID (identity), Azure Monitor (audit log ingestion). No data leaves your environment.

Pilot scope: one therapy area, one geography. Incremental onboarding: 3–5 weeks per additional use case on the same platform infrastructure.

---

## Proposed Next Step

A two-week technical evaluation: your AI team accesses the codebase and eval harness, runs it against a subset of your documents, and we review the results together. No commitment required beyond the evaluation. If the numbers hold on your data, we move to a scoped pilot.

**To start:** confirm therapy area, geography, and the primary use case. We can have the evaluation environment running within five business days.

---

*[Your Company] · [contact@yourcompany.com] · [yourcompany.com]*
