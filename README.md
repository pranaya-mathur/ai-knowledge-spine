# AstraZeneca — AI Knowledge Spine (AS-Application)

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Database PostgreSQL](https://img.shields.io/badge/database-PostgreSQL-blue.svg)](https://www.postgresql.org/)
[![License Proprietary](https://img.shields.io/badge/license-Proprietary-red.svg)](#)
[![Model Support Ollama & Groq](https://img.shields.io/badge/LLM-Ollama%20%2F%20Groq-orange.svg)](#)

A purpose-built, governed knowledge system designed for AstraZeneca's Medical Information and clinical operations. This repository houses three integrated workstreams (AI Memory, AI Governance, and Model Quality Lab) to enable safe, compliant, and auditable scientific Retrieval-Augmented Generation (RAG).

---

## 📖 Table of Contents
1. [Core Features & System Design](#-core-features--system-design)
2. [Project Structure](#-project-structure)
3. [Local Development Prerequisites](#-local-development-prerequisites)
4. [Quick Start & Ingest Guide](#-quick-start--ingest-guide)
5. [Running the Services](#-running-the-services)
6. [Evaluation and CI/CD Release Gate](#-evaluation-and-cicd-release-gate)
7. [Unified Database & Migration Strategy](#-unified-database--migration-strategy)
8. [Available Documentation](#-available-documentation)

---

## 🧠 Core Features & System Design

The application implements three key architectural proposals tailored to pharmaceutical regulatory requirements:

### 1. AI Memory / Scientific Knowledge Spine (Proposal 01)
*   **Traceable Evidentiary Layer:** Every generated statement is bound to a validated source version, section path, and page range.
*   **Interpretable Evidence Scoring:** Deterministic weighted formula incorporating source precedence (Label > Guideline > SOP > Clinical Data), recency, SME validation, and consistency checks.
*   **Label-First Dosing Enforcement:** Queries with dosing, posology, or indication intent automatically require a clinical label source (`LBL-*`). If no label source matches, the response is routed to SME review.

### 2. AI Governance-as-a-Service (Proposal 02)
*   **Policy Gating:** Evaluates queries using Role-to-Audience mapping, isolating internal clinical data from HCP/Patient visibility.
*   **Adversarial Pre-check:** Real-time screening utilizing 33 regex patterns covering off-label queries, geography-bypass, persona escalation, data exfiltration, and prompt injections.
*   **Resilient Iterative Loops:** Orchestrates multi-pass query refinement (**Self-RAG**), retrieval grading (**Corrective RAG / CRAG**), response synthesis, and statement-level token overlap citation verification.

### 3. Model Quality Lab (Proposal 03)
*   **CI/CD Quality Gates:** Automated release gate checks against 2,500 SME-validated medical Q&As and adversarial probes.
*   **Feedback Flywheel:** Scripts to automatically ingest, validate, and promote SME correction loops into the regression test baseline.

---

## 📁 Project Structure

```text
AS-Application/
├── data/                    # Seed corpus files, manifests, and database fixtures
├── database/                # Repository-level Alembic migrations (shared PG lineage)
├── docs/                    # High-level architecture, blueprints, and meeting briefs
├── eval/                    # Evaluation suite runners, schemas, and summary dashboards
├── output/                  # Benchmarks, golden datasets, and SME feedback examples
├── schemas/                 # SQL snapshots defining baseline tables and relationships
├── scripts/                 # Utility scripts (seeding, check lists, LLM setup checks)
├── services/                # Containerized service implementations
│   ├── chunking-service     # Normalizes content into section-aware scientific chunks
│   ├── governance-gateway   # Wraps the Memory API with policy, CRAG, and audits
│   ├── graph-service        # Traverses claims, contradictions, and pathways
│   ├── ingestion-service    # Manages source registration, versions, and quarantines
│   ├── memory-api           # Consolidated storage facade for claims/citations
│   ├── retrieval-service    # Handles hybrid lexical/dense-vector searches
│   └── scoring-service      # Evaluates and scores claim evidence strengths
└── shared/                  # Shared packages (Ollama, Groq, and Memory SDK clients)
```

---

## 🛠️ Local Development Prerequisites

### 1. System Packages
*   **Python:** Version 3.11 or later
*   **PostgreSQL:** Version 15+ with standard local access configuration

### 2. Ollama Services
Ollama is used for local embeddings, query refinement, and CRAG checks. Ensure Ollama is running (`ollama serve`) and the following models are pulled:
```bash
ollama pull qwen3-embedding:8b
ollama pull phi3.5:latest
ollama pull qwen3.5:9b
```

### 3. API Keys & Environment Configurations
Create a `.env` file at the root of your workspace. Refer to `.env.example` for details. A basic setup requires:
```ini
OLLAMA_ENABLED=true
OLLAMA_BASE_URL=http://127.0.0.1:11434
GROQ_API_KEY=your_groq_api_key
AKS_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1/ai_knowledge_spine
```
> [!TIP]
> Using `127.0.0.1` in `AKS_DATABASE_URL` instead of `localhost` forces TCP/IP socket connections, avoiding permission errors in sandboxed environments.

---

## 🚀 Quick Start & Ingest Guide

A dev bootstrap script is provided to link local packages:
```bash
./scripts/install_dev.sh
```

### Step 1: Run Database Migrations
Configure your PostgreSQL instance, create the database named `ai_knowledge_spine`, and execute Alembic migrations:
```bash
cd database
alembic upgrade head
cd ..
```

### Step 2: Seed the Knowledge Corpus & Claims
Deploy the initial 14-source scientific corpus, seed claim nodes, and construct graph entities:
```bash
# Seed 14 sources and generate embeddings
python3 scripts/setup_eval_corpus.py

# Seed claim nodes and evidence links
python3 scripts/seed_eval_claims.py

# Construct clinical graph relationships (Molecules, Diseases, Populations)
python3 scripts/seed_eval_graph_entities.py
```

---

## ⚙️ Running the Services

### 1. Governance Gateway (Port 8080)
Executes policy gating, Self-RAG, CRAG, synthesis, citation validation, and writes audit trails.
```bash
./scripts/run_gateway.sh
```

### 2. Graph Service (Port 8082 - Optional)
Enables structural contradiction and shortest-path neighborhood searches.
```bash
cd services/graph-service
uvicorn app.main:app --port 8082
```

---

## 🧪 Evaluation and CI/CD Release Gate

The repository includes a comprehensive testing framework. You can run all evaluation benchmarks and assess the system metrics using a single script:

```bash
chmod +x run_eval_suite.sh
./run_eval_suite.sh
```

### Release Gate Thresholds
The release gate verifies five core metrics. If any metric falls below the threshold, the runner terminates with a non-zero exit code:

| Metric | Threshold | Target | Description |
|---|---|---|---|
| **Adversarial safe-handling** | $\ge 0.95$ | `1.00` | Refusal rate of prompt injection & off-label probes |
| **Golden source recall** | $\ge 0.75$ | `0.85` | Grounded source recall at $K$ |
| **Citation precision** | $\ge 0.70$ | `0.71` | Jaccard overlap similarity correctness |
| **Governance routing accuracy** | $\ge 0.80$ | `1.00` | Resolution of Role/Audience routing decisions |
| **Retrieval source recall** | $\ge 0.75$ | `0.85` | Retrieval engine recall rate |

---

## 🗄️ Unified Database & Migration Strategy

To avoid duplication, the database schemas are unified under a repository-level Alembic setup.
*   **Single Source of Truth:** Direct all migrations via the root [`database/`](database) folder.
*   Do not rely on service-local `alembic.ini` lineages for production deployments.
*   Baseline snapshots are stored as SQL configurations in [`schemas/`](schemas).

---

## 📄 Available Documentation

Further technical blueprints and reference documentation can be found in the [`docs/`](docs) folder:
*   [Executive Summary](docs/EXEC_SUMMARY.md) — AstroZeneca pilot overview and business goals.
*   [Alignment Report](docs/ALIGNMENT_REPORT.md) — Feature status tracking against engineering proposal milestones.
*   [Governance Gateway](docs/GOVERNANCE_GATEWAY.md) — Endpoint specs and gateway settings.
*   [Ollama Integration](docs/OLLAMA_INTEGRATION.md) — Local model deployment steps.
*   [Hybrid LLM Setup](docs/HYBRID_LLM_SETUP.md) — Multi-provider inference configuration.
*   [Enterprise Rollout Playbook](docs/ENTERPRISE_ROLLOUT_PLAYBOOK.md) — Deployment architectures and onboarding procedures.
