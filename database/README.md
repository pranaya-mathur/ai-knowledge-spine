# Unified Database Migrations

This folder defines the repo-level migration lineage for the AI Knowledge Spine.

Why this exists:

- individual services currently have local Alembic scaffolds
- the shared PostgreSQL schema should still have one canonical migration history
- retrieval, graph, scoring, and memory all depend on the same underlying tables

Current strategy:

1. keep service-local scaffolds for isolated local development
2. treat `database/alembic/versions/` as the canonical shared database lineage
3. build the shared baseline from the SQL snapshots in [`schemas/`](/Users/mobcoderid-296/Desktop/AS-Application/schemas)

Note:

- `schemas/graph_model.sql` remains as a broader reference model
- the unified baseline uses `schemas/graph_support.sql` to avoid duplicate `claims` and `claim_relationships` DDL

## Files

- `alembic.ini`: repo-level Alembic config
- `alembic/env.py`: loads the unified database URL
- `alembic/versions/20260521_1000_repo_baseline.py`: baseline schema migration
- `schema_manifest.py`: ordered list of SQL files included in the baseline

## Usage

Set a PostgreSQL URL, then run:

```bash
cd /Users/mobcoderid-296/Desktop/AS-Application/database
alembic upgrade head
```

Environment variables supported:

- `AKS_DATABASE_URL`
- `DATABASE_URL`

Recommended next follow-up:

- gradually retire duplicated service-local migrations once cross-service integration hardens
- move new shared schema changes into this repo-level lineage first
