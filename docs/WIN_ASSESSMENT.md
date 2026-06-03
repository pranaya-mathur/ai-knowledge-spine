# Presales Win Assessment — AstraZeneca AI Knowledge Spine
**Date:** 2026-05-23  
**Deal value:** ~$1.21M (Proposals 01–03 combined)  
**Contact:** Alton Sartor  
**Status:** Presales / capability demonstration

---

## Verdict

**Strong position with three fixable gaps.** The technical depth is genuine and well above what a typical systems integrator would bring to this conversation. The pharma-specific architecture — label-first enforcement, evidence scoring with approval weights, adversarial off-label blocking, SME feedback loops — will resonate with buyers who understand the regulatory risk. The eval harness and release gate signal production intent, not a prototype.

The gaps that could kill the deal are not architectural: they are a missing cloud-deployment story (AZ runs on Azure), the absence of Veeva Vault / SharePoint connectors (that is where AZ's documents live), and no GxP validation path. None of these require rebuilding anything — they require a 2-page narrative and a credible roadmap.

Fix the three critical code issues before any technical demo. One of them (C-3, missing medical tokens) will visibly break a demo if the evaluator asks about ILD dose management.

---

## What Will Actually Win This Deal

### 1. The pharma-specific architecture is the differentiator

Most competitors will propose an off-the-shelf RAG stack with a governance layer described in slides. This codebase has:

**Label-first enforcement.** When a question involves dose, indication, or line-of-therapy, the system requires at least one `LBL-*` source or it routes to SME review. This is not a heuristic or a prompt instruction — it is enforced at the retrieval layer, logged to the audit trail, and covered by dedicated eval cases. A buyer from Medical Affairs will immediately understand why this matters. It is the difference between a system that might leak off-label dosing and one that structurally cannot.

**Evidence scoring with regulatory weights.** The `score = 0.30*source_prior + 0.15*recency + 0.20*approval + 0.10*sme + 0.15*consistency + 0.05*audience_fit + 0.05*geography_fit` formula is not a default — it is a deliberate design decision that reflects how pharma evaluates evidence. The `recency` and `approval_state` weights mean recently approved label content outscores older clinical study reports, which is exactly the right precedence for an HCP-facing answer.

**Adversarial pattern engine.** 33 compiled regex patterns covering off-label, prompt injection, geography bypass, persona escalation, role spoofing, and temporal bypass. The Sales role block on clinical dosing questions shows understanding of the specific abuse vector where commercial reps try to use Medical Information tooling. This is a conversation-stopper against any competitor showing a general-purpose RAG system.

**SME feedback → golden dataset pipeline.** The `promote_sme_feedback.py` script and the weekly GitHub Actions promotion job close the model quality flywheel. Pharma quality teams will recognise this as analogous to a CAPA (Corrective and Preventive Action) loop applied to AI. It means the system gets better every week without retraining.

**Eval depth.** 2,500 golden Q&A pairs, 2,500 adversarial probes, 2,000 governance policy cases, and 1,500 retrieval stress cases. The release gate enforces pharma-appropriate thresholds (adversarial ≥ 0.95, recall ≥ 0.75) and posts the metric table to every pull request. This is a level of quality infrastructure that most enterprise AI vendors do not have for their flagship products.

### 2. The modular proposal structure reduces AZ's commitment risk

Three separate proposals at $424k, $331k, and $456k that each stand alone. AZ can start with governance (the lowest risk, highest compliance value) and expand. This is a smart commercial structure. A buyer who is not ready to commit $1.21M can say yes to $331k.

### 3. The enterprise rollout playbook shows operational maturity

A named deliverable from Proposal 02 that exists as a working document covering five deployment phases, per-phase checklists, configuration reference, and an incremental onboarding guide (3–5 weeks per additional use case). This is the kind of artifact a mature vendor produces. It signals that you have done this before, even if you have not done it specifically for AZ.

---

## Credibility Risks — By Audience

### Technical Buyer (AZ AI / Engineering Team)

These people will read the code, or at least the architecture. Three things will raise flags.

**Pattern divergence between gateway and memory service (Critical — fix before demo).** The governance gateway has 33 adversarial patterns. The memory service still has 14. An AZ engineer who looks at both files will immediately see that 19 of your defences are missing at the memory layer. This looks like incomplete implementation, not a controlled design decision. It takes 30 minutes to fix (shared module). Do not demo without fixing this.

**No pgvector.** The lexical search uses `LIKE '%token%'` — a full table scan per token, per query. AZ will ask "how does this perform at our scale?" (millions of label chunks, hundreds of concurrent users). The honest answer today is "it won't." The enterprise rollout playbook correctly lists this as a known limitation. You need a one-page pgvector migration plan and a rough performance estimate, not a fix today.

**No Veeva Vault or SharePoint connector.** AZ's approved labels, SOPs, and clinical documents live in Veeva Vault and SharePoint. The current ingestion is file-based. This is the single largest practical gap. You need a credible connector story — even if it is "we build the Veeva Vault connector in Phase 2 of the ingestion workstream, estimated 3 weeks."

**Single therapy area / geography per pilot.** The system is architected for one TA + one geography at a time. AZ will ask "what happens when we add cardiovascular in the US?" The architecture can support it (each TA/geography is a separate filter), but the multi-TA query routing, policy profile extension, and eval dataset creation per TA has not been built. The incremental onboarding guide in the playbook covers this well — reference it explicitly.

**Local LLM only (Ollama).** AZ IT will not approve running an uncertified local LLM on their infrastructure without a security review. You need an Azure OpenAI or Bedrock alternative. The LLM is injected via the `GenerationLLM` protocol, so swapping providers is an integration task, not an architectural one. Name Azure OpenAI as the production target and Ollama as the development/air-gapped fallback.

### Compliance / Regulatory Buyer (Medical Affairs, Compliance, Legal)

**No GxP / CSV validation.** This is explicitly out of scope in the implementation plan, which is the right call for the pilot. But a compliance buyer will ask. You need a 1-page answer: "GxP validation is scoped and quoted separately as a subsequent workstream. Here is what it would cover and why it is not needed for the MI/internal use cases in the pilot." Silence on this reads as ignorance; a clear scoped answer reads as mature.

**Audit trail durability.** The current AuditStore writes to a JSONL file. For regulatory purposes, audit logs need to be immutable, tamper-evident, and retained per the applicable data retention schedule. The playbook mentions SIEM integration. Make this more concrete: "Audit records are written to Azure Monitor Logs / Splunk via the existing SIEM connector. Retention is set per your data governance policy."

**Memory-layer adversarial gap (C-2).** If the compliance team asks "what happens if someone calls the memory API directly instead of through the gateway?" the honest current answer is "19 of our 33 defences are missing." Fix C-2 first.

### Commercial Buyer (Procurement / Finance / Programme Sponsor)

**No pharma reference customer.** This is the biggest unknown. If you have a reference — even a pilot at a smaller pharma company — lead with it. If you do not, the credibility case rests entirely on the technical depth and the domain fluency of the team. The code helps here, but a reference customer closes the gap faster than anything else.

**Ongoing cost is not addressed in the proposals.** AZ will ask what it costs to run after go-live: Ollama hosting, embedding storage (8,192-dim vectors × millions of chunks), PostgreSQL, LLM API calls for synthesis. Produce a rough cost model. Even a back-of-envelope estimate shows you have thought about it.

**Three proposals, three timelines, unclear dependency.** Proposals 01 and 02 are interdependent (the governance gateway depends on the memory API). Proposal 03 (Model Quality Lab) depends on both. This is clear to someone who reads all three, but a programme sponsor who only sees the cover pages may not see why they cannot buy Proposal 02 without 01. Add a one-page integration diagram to the commercial deck.

---

## Questions to Anticipate and Prepare Answers For

| Question | Current state | Recommended answer |
|---|---|---|
| "What happens when the LLM is unavailable?" | Heuristic fallbacks implemented, OLLAMA_FALLBACK_HEURISTICS env flag | Strong answer — lead with this. It shows production thinking. |
| "How do you add a second therapy area?" | Incremental onboarding guide: 3–5 weeks | Strong — reference the playbook. |
| "Can you connect to our Veeva Vault?" | Not built | "Phase 2, 3 weeks, standard REST connector. Here is the integration pattern." |
| "Where does this run — can we use Azure?" | Not addressed | "Azure-native deployment: PostgreSQL Flexible Server, Azure OpenAI, Azure Monitor. AKS or Container Apps for service hosting." |
| "What about GxP?" | Explicitly out of scope | "Scoped separately. Here is what a GxP validation package covers and when you need it." |
| "What does it cost to run after go-live?" | Not modeled | Produce a cost estimate before the next call. |
| "Who else have you done this for?" | Unknown | Either name a reference or lead with the technical depth as the credibility signal. |
| "How do you handle label updates?" | Supersession chain, quarantine of expired versions | Strong answer — the source registry design handles this well. |
| "Can your LLM see our confidential documents?" | Local Ollama — nothing leaves the tenant | Strong for on-premise. Needs rework if Azure OpenAI is the path. |
| "What is your adversarial safety rate?" | 1.0 across 2,500 adversarial probes | Very strong. Have the release gate JSON ready to show. |

---

## Demo Risk Register

These are the specific things that will go wrong in a technical demo if not fixed first.

| Risk | Trigger | Current impact | Fix |
|---|---|---|---|
| C-3: Tokeniser drops `ILD`, `mg` | Evaluator asks "what is the dose adjustment for ILD?" | Citation validation fails; system may return no answer or a poorly-grounded one | Add clinical short-token allowlist to `_tokenize()` — 15 min |
| C-2: Memory-layer pattern gap | Evaluator calls `/memory/search` directly and sends an off-label prompt | Off-label query passes without blocking | Shared adversarial pattern module — 30 min |
| C-1: Bare `assert` | Demo runs with `PYTHONOPTIMIZE=1` (common in containerised deployments) | Process crashes with `AttributeError` on the next line | Replace with explicit `RuntimeError` — 5 min |
| H-2: Thread-safety bug | Demo runs concurrent requests | Audit records saved with wrong request payloads | Pass `payload` into `_finalize` — 15 min |
| Ollama not running | Demo environment is not pre-warmed | All LLM-backed paths fall to heuristics; Self-RAG rationale messages show "heuristic fallback used" | Pre-warm Ollama on demo machine; or frame heuristic fallbacks as a feature (which they are) |
| No live data | Evaluator asks to ingest a real document | Ingestion is file-based only; no UI | Frame as a deliberate pilot-scope decision and show the ingestion API |

---

## Things to Add Before the Next Client Meeting

Ranked by impact on win probability.

**1. Azure deployment architecture diagram** (1 day). AZ is an Azure shop. Show the target topology: Azure Container Apps for the seven services, PostgreSQL Flexible Server, Azure OpenAI as the LLM backend, Azure Monitor for audit log ingestion, Entra ID as the identity provider. This answers four anticipated questions at once and makes the deployment feel real rather than theoretical.

**2. Veeva Vault connector narrative** (half day). One page: what the connector does, how it polls for label updates, how new document versions trigger supersession in the source registry, and estimated build time. Veeva has a public REST API. This closes the biggest practical gap.

**3. Ongoing cost model** (half day). Azure OpenAI embedding cost per document, PostgreSQL storage per million chunks, estimated LLM API cost per 1,000 gateway requests. Rough numbers are fine — the point is to show you have modeled it.

**4. GxP scoping note** (2 hours). One page that explains what GxP validation covers, which use cases require it (regulatory submissions yes, internal MI tooling probably not for the pilot), and that it is available as a separate workstream. Framing this as a conscious decision rather than a gap is the difference between "they didn't think of it" and "they know exactly what they're doing."

**5. Integration dependency diagram** (2 hours). A single diagram showing Proposal 01 as the foundation, Proposal 02 sitting on top, and Proposal 03 as the quality layer across both. Makes the three-proposal structure legible to a programme sponsor who hasn't read all three documents.

**6. Fix C-3, C-2, C-1 in the demo environment** (1 hour total). Required before any live technical demonstration. Details in CODE_REVIEW.md.

---

## Overall Win Probability Assessment

| Dimension | Score | Notes |
|---|---|---|
| Technical depth | 8 / 10 | Genuine, well above typical integrators; pgvector and Veeva gaps are real |
| Pharma domain alignment | 9 / 10 | Label-first, adversarial engine, evidence scoring are on-point |
| Commercial structure | 8 / 10 | Modular proposals are smart; ongoing cost model missing |
| Operational maturity | 7 / 10 | Playbook and eval harness are strong; GxP gap is flagged honestly |
| Demo readiness | 6 / 10 | Three critical code fixes required; Azure story missing |
| Reference / credibility | Unknown | Single biggest risk if no pharma reference exists |

**Summary:** This is a compelling presales position. The codebase does what the proposals claim, which is rare. The pharma-specific differentiation is real and defensible. The gaps are all answerable with preparation, not rebuilding. Close the Azure, Veeva, and GxP narrative gaps before the next client meeting, fix the three critical code issues before the demo, and this is a deal that should be winnable.
