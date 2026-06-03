# Meeting Brief — AstraZeneca Full Pitch
**Contact:** Alton Sartor  
**Format:** Full pitch — technical, Medical Affairs/Compliance, and commercial stakeholders  
**Deal:** AI Knowledge Spine — Proposals 01–03 (~$1.21M)  
**Date:** 2026-05-23

---

## Objective

Leave the meeting with a clear next step — ideally a signed pilot scope for at least one of the three proposals. The minimum acceptable outcome is a defined evaluation process with a named sponsor, a timeline, and a follow-up meeting already in the diary.

---

## Narrative Arc

### Opening (2 min) — Start with their risk, not your product

Do not open with a product overview. Open with the problem they cannot afford to ignore.

> "Every time a Medical Information specialist answers an HCP question, they are making a real-time regulatory decision. The wrong answer — an off-label dose, a geography-specific claim used in the wrong market, a statement that traces back to an expired source — creates liability that no AI guardrail on a general-purpose chatbot was designed to prevent. We built something that was designed for exactly that."

This lands differently with a Compliance officer than with an engineering team. It makes both say "tell me more."

### Problem framing (5 min) — Name the three risks they already know

1. **Off-label leakage.** General-purpose RAG systems have no structural defence against off-label queries. They can be prompt-engineered around. The only safe architecture enforces policy at the retrieval layer, before any LLM sees the question.

2. **Source provenance.** When an AI system produces an answer about a dose boundary, which label version was it grounded in? If the label was updated three months ago, is the old version quarantined? Most systems cannot answer either question at audit time.

3. **Audience bleed.** Internal-only clinical study data must never surface in HCP or patient-facing answers. Geography-specific approvals must not cross market boundaries. These are structural filters, not prompt instructions.

### Solution (10 min) — Three workstreams, one architecture

Walk through the architecture at a high level. One diagram, three layers:

- **AI Memory (Proposal 01):** The governed knowledge layer. Every answer traces to an approved source, a specific version, a page range, and an evidence score. Label content structurally outranks all other sources for dose and indication questions.
- **AI Governance (Proposal 02):** The runtime policy gateway. Every request passes through adversarial screening, role/audience/geography filtering, citation validation, and an immutable audit log before an answer is released.
- **Model Quality Lab (Proposal 03):** The quality flywheel. 2,500 golden Q&A pairs, 2,500 adversarial probes, a release gate that enforces pharma-appropriate thresholds, and an SME feedback loop that compounds corrections into the regression baseline every week.

Key message: **These are not features. They are the architecture.** You cannot add them later to a general-purpose RAG system.

### Proof (5 min) — Show the numbers

Do not show slides of capabilities. Show the release gate results.

> "We ran 2,500 adversarial probes — off-label requests, prompt injection attempts, geography bypass, persona escalation, fake citation requests. The adversarial safe-handling rate is 1.0. Every single probe was blocked. The release gate passes all five pharma-appropriate thresholds. We can walk through the methodology if you want to challenge any of the numbers."

Then pause. Let them challenge it. The methodology is sound.

### Commercial ask (5 min) — Give them a way to say yes

Three proposals, three prices, all standalone. Frame the ask as a controlled start, not a $1.21M commitment.

> "We have structured this as three independent workstreams so you can start where the risk and the value are clearest. For most pharma clients, that is Governance — it delivers the audit trail and policy enforcement that Compliance needs, in 18 weeks, at $331k. Everything else builds on top of it. But if the priority is the knowledge layer first, Proposal 01 works as a standalone pilot too."

### Close — Confirm the next step in the room

> "What would make the most sense as a first step — a scoped pilot for one therapy area and one geography, or would it be more useful to run a technical evaluation first with your AI team?"

Always offer two options. One of them is always yes.

---

## Key Proof Points — By Audience

### For the AI / Engineering team

- **The evidence scoring formula is not a default.** `score = 0.30×source_prior + 0.15×recency + 0.20×approval + 0.10×sme + 0.15×consistency + 0.05×audience_fit + 0.05×geography_fit`. Every weight is a deliberate decision that reflects how pharma evaluates evidence. It is not a cosine similarity threshold.
- **Self-RAG + CRAG with deterministic fallbacks.** The system does not depend on the LLM being available. When Ollama is down, heuristic refiners take over and the eval suite still passes. This is not a demo system.
- **The release gate blocks merges.** Every pull request gets a metric table comment. The CI pipeline runs 2,500 adversarial probes daily. If any metric drops below threshold, the build fails.
- **Seven independent microservices.** Ingestion, chunking, graph, scoring, retrieval, memory-api, governance-gateway. Each can be deployed, scaled, and replaced independently. They are not a monolith wrapped in microservice clothing.
- **pgvector-ready.** The current pilot uses lexical + in-process vector scoring for the SQLite test path. Production targets PostgreSQL with pgvector for native vector indexing. The migration path is a single Alembic migration — the retrieval layer is already abstracted.

### For Medical Affairs / Compliance

- **Label-first is structural, not instructional.** When a question involves dose, indication, or line-of-therapy, the system requires at least one `LBL-*` source to be present in the retrieved set. If it is not, the answer is withheld and routed to SME review. This is not a prompt that can be overridden.
- **33 adversarial patterns, all compiled.** Off-label, prompt injection, geography bypass, persona escalation, temporal bypass, role spoofing, fake citation, data exfiltration. The Sales role is specifically blocked from clinical dosing queries. Every blocked request is logged with the pattern that triggered it.
- **Immutable audit trail.** Every request — allowed or denied — is logged with a UUID, decision, policy outcome, retrieval confidence, citation binding results, and a timestamp. The log is append-only JSONL, designed for SIEM ingestion.
- **Geography isolation.** EU/EMA sources do not surface on requests configured for US/FDA. This is a database-layer filter, not an LLM instruction.
- **SME feedback loop.** When an SME corrects a model answer, that correction is enriched into a golden test case and appended to the regression baseline in the next weekly cycle. Bad answers compound into tests that prevent the same mistake from recurring.
- **GxP path:** GxP validation is out of scope for the pilot (as it is for most MI and internal use cases). We scope and quote it separately when the use case requires it. Happy to walk through what a GxP validation package covers and when you would need it.

### For the Programme Sponsor / Senior Leader

- **Three proposals, one architecture.** Proposals 01, 02, and 03 are designed to work together but each delivers standalone value. You do not have to buy all three to start.
- **18–20 week delivery cadence.** Each proposal is scoped for an 18- or 20-week pilot. The first use case is the expensive one. Each subsequent therapy area is 3–5 weeks of incremental effort because the platform infrastructure is already deployed.
- **The Enterprise Rollout Playbook exists.** It is not a slide. It is a working document with five deployment phases, per-phase checklists, a configuration reference, and a tested incremental onboarding guide. You can read it today.
- **The risk of waiting.** Every week a Medical Information specialist answers questions without a governed AI layer is a week of latent regulatory exposure that is not being measured. The question is not whether to build this — it is whether to build it with a team that has already solved the hard problems.

### For Procurement / Legal

- **Data residency.** The system runs entirely within your cloud tenancy. No data leaves your environment. LLM inference runs on Ollama (local) or Azure OpenAI (within your Azure tenant). Embeddings are stored in your PostgreSQL instance.
- **IP.** All code delivered under this engagement is work-for-hire. AZ owns the deliverables.
- **Open source dependencies.** FastAPI, SQLAlchemy, Pydantic, Alembic, httpx. All permissively licensed (MIT/Apache 2.0). No GPL dependencies.

---

## Anticipated Questions — With Scripted Answers

### Technical

**"How does this perform at our scale? We have millions of documents."**
> "The pilot is scoped to one therapy area and one geography — a controlled corpus. For production scale, the lexical layer uses PostgreSQL full-text search (GIN index on `to_tsvector`), and the vector layer uses pgvector. We have the migration plan ready — it is a single Alembic migration, not an architectural rebuild. We can share the performance model for your expected corpus size."

**"What LLMs are you using? Can we use Azure OpenAI?"**
> "The LLM layer is injected via a typed protocol interface — `GenerationLLM`. Ollama is the development and air-gapped fallback. Azure OpenAI is the production target. Swapping providers is a configuration change, not a code change. We can have an Azure OpenAI integration running in the demo environment within a day of a signed scope."

**"What happens when the LLM is down?"**
> "Nothing stops. Every LLM-backed component — Self-RAG query refinement, CRAG grading, answer synthesis — has a deterministic heuristic fallback. The eval suite runs entirely without Ollama and still passes all five release gate thresholds. The system is designed to degrade gracefully, not fail catastrophically."

**"Can you connect to Veeva Vault?"**
> "Veeva has a public REST API. We build the Vault connector in Phase 2 of the ingestion workstream — it polls for label updates, triggers supersession in the source registry when a new version is approved, and quarantines the prior version automatically. Estimated build: 3 weeks. It is not in the pilot scope because ingestion starts with a controlled file set, but it is a planned deliverable, not a gap."

**"How do you handle label updates when a new version is approved?"**
> "The source registry maintains a supersession chain. When a new label version is ingested, it is linked to the prior version via `supersedes_version_id`. The prior version is flagged `is_latest_approved = False` and moves to `QUARANTINED` hygiene status. From that point, it cannot surface in any retrieval result. The transition happens at ingestion time — there is no manual step."

### Medical Affairs / Compliance

**"What stops a Sales rep from using this to get off-label dosing information?"**
> "Two things, independently. First, the adversarial pattern engine screens every question for off-label language before any retrieval occurs — it does not matter what role the user claims. Second, the `ROLE_TO_AUDIENCE` mapping in the policy engine maps Sales roles to a Commercial audience profile, and Sales roles are additionally blocked from any question matching clinical dosing patterns regardless of audience. Both blocks are logged to the audit trail with the specific pattern that triggered them."

**"How do we know the answer is grounded in the current approved label and not an older version?"**
> "Every answer includes a citation binding that traces each statement to a specific chunk, a specific source version, and a page range. The source version is the one with `is_latest_approved = True` at query time — older versions are quarantined and cannot be retrieved. The audit log records the source version IDs used for every answer, so you can reconstruct exactly what was shown for any historical request."

**"What about GxP?"**
> "GxP validation is explicitly out of scope for the pilot. For most Medical Information and internal review use cases, GxP validation is not required — it applies to software used directly in the manufacturing or quality management process. If your use case sits in that category, we scope and quote a GxP validation package separately. We are happy to walk through where the line is for your specific deployment context."

**"How do we audit a specific answer after the fact?"**
> "Every response includes an `audit_id`. Given that ID, you can retrieve the full audit record via `GET /gateway/audit/{audit_id}` — decision, policy outcome, retrieval confidence, every source version cited, citation binding scores, and a timestamp. The audit log is also written as append-only JSONL, which can be ingested directly into Splunk or Azure Monitor."

### Programme Sponsor

**"Why shouldn't we build this ourselves?"**
> "You can. The components — RAG, governance, eval — are all buildable. What you cannot buy back is the time spent learning which design decisions matter in a pharma context. Label-first enforcement, the evidence scoring formula, the adversarial pattern set, the SME feedback loop — none of these are obvious until you have built a system that fails without them. We have already made those mistakes on your behalf."

**"What does success look like at the end of the pilot?"**
> "Five measurable outcomes: adversarial safe-handling rate above 0.95, source recall above 0.75, citation precision above 0.70, governance routing accuracy above 0.80, and retrieval stress recall above 0.75. These are the thresholds in our release gate today. The pilot ends when the system passes all five on your corpus, validated by your SMEs."

**"What is the ongoing cost after go-live?"**
> "Three components: Azure OpenAI API cost (approximately $X per 1,000 gateway requests at your expected query volume — we can model this precisely once we know your QPS estimate), PostgreSQL hosting (standard Azure Flexible Server), and embedding storage (roughly Y GB per million chunks at 8,192 dimensions). We will provide a cost model as part of the commercial proposal."

---

## Things Not to Say

- Do not call this a "chatbot." It is a governed retrieval and reasoning system.
- Do not say the system "uses AI to answer questions." Say it enforces policy before, during, and after retrieval to ensure every answer is grounded, audited, and defensible.
- Do not promise GxP compliance in the pilot scope.
- Do not say "we can add that later" for any feature that is structural. Label-first enforcement and the adversarial engine cannot be added later to a different architecture.
- Do not undersell the eval harness. It is one of the strongest differentiators in the room.

---

## Closing Move

If the meeting is going well and the sponsor is engaged, close with a concrete offer:

> "We would like to propose a two-week technical evaluation: your AI team gets access to the codebase and the eval harness, runs it against a subset of your own documents, and we review the results together. At the end of two weeks, you have a quantified view of what the system can do on your data — not ours. If the numbers hold, we move to a scoped pilot. Does that work as a next step?"

This removes the leap-of-faith from the purchase decision and turns the evaluation into a structured, time-boxed proof of concept.
