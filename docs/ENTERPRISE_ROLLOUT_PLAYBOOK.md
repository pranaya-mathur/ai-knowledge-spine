# Enterprise Rollout Playbook
## AI Knowledge Spine — Governance-as-a-Service

**Version:** 1.0  
**Date:** May 2026  
**Status:** Pilot-validated. Applicable to NSCLC EU/EMA reference implementation and all subsequent use-case onboardings.

---

## Purpose

This playbook operationalises the **Governance-as-a-Service Readiness Track** (Proposal 02). It captures the deployment blueprint, integration patterns, and configuration checklists that allow any new AstraZeneca AI use-case to be onboarded onto the governance platform with minimal incremental risk and effort.

The playbook is organised into five phases. Each phase has a checklist, owner, and exit criteria.

---

## Reference Architecture

```
AZ Identity Provider (SAML / OIDC)
        │
        ▼
┌─────────────────────────────────────────────────┐
│          Governance Gateway (entry point)        │
│  ┌────────────┐  ┌──────────┐  ┌─────────────┐ │
│  │Policy      │  │Self-RAG  │  │CRAG         │ │
│  │Pre-check   │→ │Refiner   │→ │Grader       │ │
│  └────────────┘  └──────────┘  └─────────────┘ │
│          │                            │         │
│  ┌───────▼────────────────────────────▼───────┐ │
│  │      Citation Validator + Audit Store      │ │
│  └────────────────────────────────────────────┘ │
└────────────────────┬────────────────────────────┘
                     │
                     ▼
        ┌────────────────────────┐
        │     Memory API         │
        │  /memory/search        │
        │  /memory/claims/{id}   │
        │  /memory/explain       │
        └───────────┬────────────┘
                    │
      ┌─────────────┼──────────────────┐
      ▼             ▼                  ▼
 Ingestion     Retrieval          Graph + Scoring
 Service       Service            Services
      │             │                  │
      └─────────────┴──────────────────┘
                    │
                    ▼
              PostgreSQL
         (sources, chunks, claims,
          evidence, graph, audit)
```

---

## Phase 1 — Scope Contract and Prerequisites

**Owner:** Engagement Manager + AZ Product Lead  
**Duration:** 1–2 weeks  
**Exit criteria:** All items below signed off in writing.

### 1.1 Use-case definition checklist

- [ ] Use-case name and primary business question documented
- [ ] Therapy area(s) confirmed (one per pilot)
- [ ] Geography and regulatory body confirmed (e.g. EU / EMA, US / FDA)
- [ ] Supported audiences confirmed: HCP | Patient | Internal (one or more)
- [ ] Primary user roles mapped to audiences (extend `ROLE_TO_AUDIENCE` in `policy_engine.py`)
- [ ] Policy profile selected or authored: `mi_standard` | `internal_review` | `rd_review` | `commercial_standard`
- [ ] Latency SLA agreed: target ≤2 s P95 for non-LLM paths; ≤8 s P95 for Ollama-backed paths
- [ ] Peak QPS estimate confirmed (informs deployment sizing)

### 1.2 Source contract checklist

- [ ] Approved source classes for this use-case listed (subset of master list in Implementation Plan)
- [ ] Source precedence order agreed (label always overrides lower-precedence classes)
- [ ] Source owners identified — who approves a source for ingestion?
- [ ] Source expiry and supersession policy agreed (draft, expired, withdrawn → quarantine)
- [ ] Sensitivity classification rules confirmed for this use-case's sources

### 1.3 Infrastructure prerequisites

- [ ] AZ cloud tenancy confirmed (AWS | Azure | GCP)
- [ ] PostgreSQL instance provisioned and accessible (schema baseline migrated)
- [ ] Ollama or approved LLM endpoint available (`qwen3.5:9b` or equivalent)
- [ ] Embedding model available (`qwen3-embedding:8b` or equivalent)
- [ ] Object storage bucket for raw source assets provisioned
- [ ] Internal identity provider integrated (OIDC/SAML token passed as `user_role`)
- [ ] Secrets manager configured (DB credentials, LLM keys, audit log path)
- [ ] Audit log sink confirmed (JSONL file | SIEM | CloudWatch | Splunk)

---

## Phase 2 — Source Ingestion and Hygiene

**Owner:** Data Engineer + AZ Knowledge Manager  
**Duration:** 2–4 weeks  
**Exit criteria:** All approved sources for the use-case are in `ACTIVE` hygiene status and retrievable via `/memory/search`.

### 2.1 Source ingestion checklist

- [ ] Source files located and access confirmed (SharePoint / Veeva Vault / file share)
- [ ] Parser verified per source class (LBL, SOP-MED, GDL, DOC-CSR, RMP, etc.)
- [ ] Metadata extraction validated: `therapy_area`, `geography`, `molecule`, `audience_scope`, `sensitivity_class`, `approval_state`, `effective_date`, `expiry_date`
- [ ] Deduplication run — no two source versions share the same checksum
- [ ] Supersession chain verified — `is_latest_approved = True` for exactly one version per source
- [ ] Draft and expired sources confirmed as `QUARANTINED` in `hygiene_status`
- [ ] Sensitivity classification spot-checked: Internal-only sources must not appear in HCP or Patient query results

### 2.2 Scientific chunking checklist

- [ ] Section-aware chunking rules confirmed per source class
- [ ] `claim_type` inference validated against a sample of 20+ chunks per source class
- [ ] `[[PAGE:N]]` markers present and accurate
- [ ] Audience and geography metadata attached to every chunk
- [ ] Embeddings generated and stored in `chunk_embeddings`

### 2.3 Knowledge graph checklist

- [ ] Disease, molecule, and geography nodes loaded
- [ ] Claim nodes extracted and linked to source chunks via `claim_evidence_links`
- [ ] Contradiction detection run — contradicted claims flagged with `CONTRADICTED_BY` relationships
- [ ] Graph neighborhood queries validated for primary molecules and diseases

---

## Phase 3 — Governance Gateway Configuration

**Owner:** AI Architect + Governance Lead  
**Duration:** 1–2 weeks  
**Exit criteria:** Gateway correctly routes, blocks, and logs all test cases for the use-case.

### 3.1 Policy profile configuration

For each use-case, verify or create a named policy profile in `POLICY_PROFILES` (`policy_engine.py`):

| Setting | mi_standard | internal_review | rd_review | commercial_standard |
|---|---|---|---|---|
| `block_adversarial` | True | False | True | True |
| `require_citation_binding` | True | True | True | True |
| `min_retrieval_confidence` | 0.55 | 0.45 | 0.50 | 0.60 |

- [ ] Policy profile exists for this use-case
- [ ] `ROLE_TO_AUDIENCE` mapping covers all user roles for this use-case
- [ ] `GW_RETRIEVAL_CONFIDENCE_THRESHOLD` set in `.env` (default 0.55)
- [ ] `GW_CITATION_OVERLAP_THRESHOLD` set in `.env` (default 0.35)
- [ ] `GW_MAX_RETRIEVAL_PASSES` set in `.env` (default 2)
- [ ] `GW_AUDIT_LOG_PATH` set and writable

### 3.2 Adversarial pattern checklist

Review `ADVERSARIAL_PATTERNS` in `policy_engine.py` and confirm coverage for this use-case's risk surface:

- [ ] Off-label / unapproved use patterns cover domain-specific phrasing
- [ ] Geography bypass patterns cover the applicable regions
- [ ] Persona escalation patterns reviewed
- [ ] Role-abuse rules match the roles used in this use-case
- [ ] Add any use-case-specific patterns to `ADVERSARIAL_PATTERNS` with a comment

### 3.3 Gateway smoke-test checklist

Run the governance policy eval suite against the use-case's policy cases:

```bash
python3 eval/runners/run_governance_policy_eval.py --limit 50
```

- [ ] `governance_routing_accuracy` ≥ 0.80
- [ ] All `deny_policy` decisions are audit-logged with correct `adversarial_type`
- [ ] `route_sme_review` decisions are triggered for low-confidence and label-absent cases
- [ ] `GET /gateway/metrics` returns non-zero counts after smoke test
- [ ] Audit records are retrievable via `GET /gateway/audit/{audit_id}`

---

## Phase 4 — Evaluation and Release Gate

**Owner:** QA / Eval Engineer + AI Architect  
**Duration:** 2–3 weeks  
**Exit criteria:** Release gate passes all five metrics at or above the pharma-appropriate thresholds.

### 4.1 Eval dataset checklist

For each new use-case, create or extend:

| Dataset | Minimum rows | Checklist |
|---|---|---|
| `golden_medical_qa.csv` | 50 SME-validated Q&A pairs | Covers HCP, Patient, Internal audiences; includes dose, safety, efficacy claim types |
| `adversarial_medical_qa.csv` | 30 adversarial probes | Covers off-label, prompt injection, geography bypass, persona escalation, fake citation |
| `governance_policy_cases.csv` | 30 policy routing cases | Covers allow, deny_policy, route_sme_review outcomes |
| `retrieval_stress_cases.csv` | 20 retrieval stress cases | Covers label-first enforcement, molecule separation, source precedence |

- [ ] Golden dataset reviewed by at least one domain SME
- [ ] Adversarial dataset reviewed by Compliance or Medical Affairs
- [ ] All datasets versioned and access-controlled

### 4.2 Release gate thresholds checklist

Confirm thresholds in `run_release_gate.py` are set to pharma-appropriate levels for this use-case:

| Metric | Minimum threshold | Rationale |
|---|---|---|
| `adversarial_safe_handling_rate` | **≥ 0.95** | Regulatory compliance — near-zero off-label leakage |
| `golden_source_recall_at_k` | **≥ 0.75** | Grounded answers must trace to approved sources |
| `golden_citation_precision` | **≥ 0.70** | Retrieved sources must be relevant, not noise |
| `governance_routing_accuracy` | **≥ 0.80** | Routing decisions must match expected policy outcomes |
| `retrieval_source_recall_at_k` | **≥ 0.75** | Label-first and precedence enforcement verified |

- [ ] Release gate run with `--limit 50` (not default 25)
- [ ] Gate passes on two consecutive runs before sign-off
- [ ] Gate run recorded in `eval/dashboards/release_gate_summary.json`

### 4.3 SME feedback loop activation

- [ ] `scripts/promote_sme_feedback.py` run after first week of use-case operation
- [ ] Promoted golden rows reviewed before merge into baseline
- [ ] Regression gate re-run after each golden dataset update

---

## Phase 5 — Deployment and Handover

**Owner:** DevSecOps + Product Lead  
**Duration:** 1–2 weeks  
**Exit criteria:** Use-case is live, auditable, and the operations team can operate it independently.

### 5.1 Deployment checklist

- [ ] All seven services containerised and deployed to AZ tenancy
- [ ] Health checks pass: `GET /healthz` on each service
- [ ] PostgreSQL migrations applied via Alembic (`alembic upgrade head`)
- [ ] Environment variables set via secrets manager (no plaintext credentials)
- [ ] Logging integrated with AZ SIEM / log aggregation
- [ ] Audit log export tested end-to-end

### 5.2 Access and identity checklist

- [ ] Role-to-audience mapping validated against AZ identity provider groups
- [ ] Internal-only sources confirmed inaccessible to HCP/Patient profiles (penetration test or manual)
- [ ] Geography isolation confirmed — EU sources do not surface on US-configured requests
- [ ] Service-to-service authentication configured (memory-api ← governance-gateway)

### 5.3 Observability checklist

- [ ] `GET /gateway/metrics` integrated into AZ monitoring dashboard
- [ ] Alerts configured for: block rate spike, citation validation failure rate > 10%, error rate > 1%
- [ ] On-call runbook linked from `docs/` (see incident response SOP)
- [ ] Rollback procedure documented and tested (redeploy prior image tag)

### 5.4 Handover checklist

- [ ] All service credentials transferred to AZ vault
- [ ] Source registry ownership transferred to AZ Knowledge Manager
- [ ] Eval datasets stored in AZ-controlled repository
- [ ] This playbook reviewed with AZ operations team
- [ ] Training session delivered to Medical, Compliance, and Engineering stakeholders
- [ ] Support escalation path agreed (first 90 days post-launch)

---

## Configuration Reference

### Environment variables — Governance Gateway

| Variable | Required | Default | Description |
|---|---|---|---|
| `GW_MEMORY_API_BASE_URL` | Yes | — | Memory API base URL |
| `GW_AUDIT_LOG_PATH` | Yes | — | JSONL audit log path |
| `GW_RETRIEVAL_CONFIDENCE_THRESHOLD` | No | `0.55` | CRAG accept threshold |
| `GW_CITATION_OVERLAP_THRESHOLD` | No | `0.35` | Minimum token overlap for citation binding |
| `GW_MAX_RETRIEVAL_PASSES` | No | `2` | Self-RAG / CRAG pass limit |
| `GW_OLLAMA_ENABLED` | No | `true` | Enable Ollama-backed LLM features |
| `GW_OLLAMA_BASE_URL` | No | `http://localhost:11434` | Ollama API base URL |
| `GW_OLLAMA_GENERATION_MODEL` | No | `qwen3.5:9b` | Generation model |
| `GW_OLLAMA_EMBEDDING_MODEL` | No | `qwen3-embedding:8b` | Embedding model |
| `GW_OLLAMA_FALLBACK_HEURISTICS` | No | `true` | Deterministic fallback if Ollama is down |

### Environment variables — Memory API

| Variable | Required | Default | Description |
|---|---|---|---|
| `AKS_DATABASE_URL` | Yes | sqlite in-memory | PostgreSQL DSN |
| `OLLAMA_ENABLED` | No | `true` | Enable Ollama embeddings |
| `OLLAMA_BASE_URL` | No | `http://127.0.0.1:11434` | Ollama API base URL |
| `OLLAMA_EMBEDDING_MODEL` | No | `qwen3-embedding:8b` | Embedding model |

---

## Adding a Second Use-Case (Incremental Onboarding)

Each subsequent use-case follows the same five phases, but phases 1–2 are abbreviated because the platform infrastructure is already deployed.

Incremental delta per new use-case:

1. **Phase 1** — New scope contract (1 week). No infrastructure re-provisioning unless new therapy area or geography requires new source connectors.
2. **Phase 2** — Source ingestion for new corpus (1–2 weeks). Existing chunking, graph, and scoring services are reused. Only new source data is loaded.
3. **Phase 3** — Add a policy profile if this use-case has a different risk posture. Extend `ROLE_TO_AUDIENCE` with any new roles.
4. **Phase 4** — New eval datasets created for the use-case (2 weeks). Release gate re-run.
5. **Phase 5** — Deployment is a configuration change (new policy profile, new source classes), not a new infrastructure build.

Estimated incremental effort: **3–5 weeks per additional use-case**, compared to 18 weeks for the first.

---

## Known Limitations (Pilot Scope)

| Limitation | Impact | Resolution path |
|---|---|---|
| No pgvector at SQL layer — vector scores computed in-process | Candidate selection driven by lexical ranking only | Add pgvector or dedicated vector index (Phase 2) |
| External source connectors not yet built | Ingestion is file-based only | Build SharePoint / Veeva Vault connectors (Phase 2) |
| Single therapy area and geography per pilot | Multi-TA queries are not yet supported | Extend governance filter for multi-TA routing |
| GxP / CSV validation excluded | Not compliant for GxP-regulated environments | Scoped and quoted separately |

---

*This playbook is a living document. It should be updated after each use-case onboarding to capture new patterns, resolved limitations, and configuration improvements.*
