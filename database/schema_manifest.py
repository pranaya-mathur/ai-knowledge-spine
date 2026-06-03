from __future__ import annotations

from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = REPO_ROOT / "schemas"


BASELINE_SQL_FILES = [
    "source_registry.sql",
    "chunks.sql",
    "claims.sql",
    "evidence_assessments.sql",
    "graph_support.sql",
    "retrieval_support.sql",
    "eval_cases.sql",
    "evidence_runtime_views.sql",
]


def iter_baseline_paths() -> list[Path]:
    return [SCHEMA_DIR / filename for filename in BASELINE_SQL_FILES]
