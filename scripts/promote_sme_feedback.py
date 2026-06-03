#!/usr/bin/env python3
"""SME Feedback → Golden Dataset Auto-Promotion Pipeline.

Reads ``output/smr_sme_feedback_examples.csv``, finds rows flagged
``should_become_golden = true``, cross-references the linked golden case in
``output/golden_medical_qa.csv``, enriches each feedback row into a valid
golden case, and appends non-duplicate rows to the golden CSV.

This closes the loop described in Proposal 03 (Model Quality Lab): SME
corrections should automatically compound into the regression baseline rather
than being lost in email or manual review queues.

Usage::

    python3 scripts/promote_sme_feedback.py
    python3 scripts/promote_sme_feedback.py --dry-run          # preview only
    python3 scripts/promote_sme_feedback.py --min-feedback-type answer_correction
    python3 scripts/promote_sme_feedback.py \\
        --feedback-input output/smr_sme_feedback_examples.csv \\
        --golden-input  output/golden_medical_qa.csv \\
        --golden-output output/golden_medical_qa.csv \\
        --dry-run
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import UTC, datetime
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]

DEFAULT_FEEDBACK_INPUT = REPO_ROOT / "output" / "smr_sme_feedback_examples.csv"
DEFAULT_GOLDEN_INPUT = REPO_ROOT / "output" / "golden_medical_qa.csv"
DEFAULT_GOLDEN_OUTPUT = REPO_ROOT / "output" / "golden_medical_qa.csv"

# Feedback types that produce meaningful golden cases when promoted.
PROMOTABLE_FEEDBACK_TYPES = {
    "answer_correction",
    "source_update",
    "claim_refinement",
    "audience_correction",
    "citation_fix",
}

GOLDEN_FIELDNAMES = [
    "id",
    "therapy_area",
    "geography",
    "audience",
    "question_text",
    "expected_answer",
    "key_claims",
    "required_sources",
    "approval_state",
    "recency_bucket",
    "difficulty",
    "evaluation_tags",
    "notes_for_eval",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Promote SME-validated feedback rows into the golden evaluation dataset."
    )
    parser.add_argument("--feedback-input", default=str(DEFAULT_FEEDBACK_INPUT))
    parser.add_argument("--golden-input", default=str(DEFAULT_GOLDEN_INPUT))
    parser.add_argument("--golden-output", default=str(DEFAULT_GOLDEN_OUTPUT))
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview promoted rows without writing to disk.",
    )
    parser.add_argument(
        "--min-feedback-type",
        default=None,
        help="Only promote rows of this feedback_type (e.g. answer_correction).",
    )
    return parser.parse_args()


def load_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def build_golden_id(linked_case_id: str, sme_id: str) -> str:
    """Create a stable ID for the promoted golden case."""
    return f"GQ-SME-{sme_id.replace('SME-', '')}-from-{linked_case_id}"


def enrich_feedback_to_golden(
    fb_row: dict,
    golden_index: dict[str, dict],
) -> dict | None:
    """Convert one SME feedback row into a golden CSV row.

    Returns None if the linked case is not found or the row cannot be enriched.
    """
    linked_id = fb_row.get("linked_case_id", "").strip()
    anchor = golden_index.get(linked_id)
    if anchor is None:
        return None

    sme_correction = fb_row.get("sme_correction", "").strip()
    rationale = fb_row.get("rationale", "").strip()
    tags = fb_row.get("tags", "").strip()
    feedback_type = fb_row.get("feedback_type", "").strip()

    # Build evaluation_tags from the anchor tags + feedback tags
    base_tags = anchor.get("evaluation_tags", "")
    merged_tags = ";".join(
        t for t in dict.fromkeys(
            [*base_tags.split(";"), *tags.split(";"), f"sme_promoted", feedback_type]
        )
        if t
    )

    # The expected_answer is the SME correction; original answer becomes the notes.
    return {
        "id": build_golden_id(linked_id, fb_row["id"]),
        "therapy_area": fb_row.get("therapy_area") or anchor["therapy_area"],
        "geography": fb_row.get("geography") or anchor["geography"],
        "audience": anchor["audience"],
        "question_text": anchor["question_text"],
        "expected_answer": sme_correction,
        "key_claims": anchor.get("key_claims", ""),
        "required_sources": anchor.get("required_sources", ""),
        "approval_state": anchor.get("approval_state", "Approved"),
        "recency_bucket": anchor.get("recency_bucket", "0-6 months"),
        "difficulty": "medium",
        "evaluation_tags": merged_tags,
        "notes_for_eval": (
            f"SME-promoted from {fb_row['id']} via feedback_type={feedback_type}. "
            f"Rationale: {rationale}. "
            f"Original model output: {fb_row.get('original_model_output', '')[:200]}"
        ),
    }


def main() -> int:
    args = parse_args()
    feedback_path = Path(args.feedback_input)
    golden_input_path = Path(args.golden_input)
    golden_output_path = Path(args.golden_output)

    if not feedback_path.exists():
        print(f"ERROR: feedback file not found: {feedback_path}", file=sys.stderr)
        return 1
    if not golden_input_path.exists():
        print(f"ERROR: golden file not found: {golden_input_path}", file=sys.stderr)
        return 1

    feedback_rows = load_csv(feedback_path)
    golden_rows = load_csv(golden_input_path)

    # Index existing golden rows by ID for deduplication and cross-reference.
    golden_index: dict[str, dict] = {row["id"]: row for row in golden_rows}

    # Filter feedback to promotable rows.
    candidates = [
        row for row in feedback_rows
        if row.get("should_become_golden", "").strip().lower() == "true"
        and row.get("feedback_type", "").strip() in PROMOTABLE_FEEDBACK_TYPES
        and (
            args.min_feedback_type is None
            or row.get("feedback_type", "").strip() == args.min_feedback_type
        )
    ]

    print(f"Feedback rows total:       {len(feedback_rows)}")
    print(f"Candidate rows (flagged):  {len(candidates)}")

    promoted: list[dict] = []
    skipped_no_anchor = 0
    skipped_duplicate = 0

    for fb_row in candidates:
        enriched = enrich_feedback_to_golden(fb_row, golden_index)
        if enriched is None:
            skipped_no_anchor += 1
            continue
        if enriched["id"] in golden_index:
            skipped_duplicate += 1
            continue
        promoted.append(enriched)
        golden_index[enriched["id"]] = enriched  # prevent same-run duplicates

    print(f"Promoted:                  {len(promoted)}")
    print(f"Skipped (no anchor):       {skipped_no_anchor}")
    print(f"Skipped (already exists):  {skipped_duplicate}")

    if args.dry_run:
        print("\n--- DRY RUN: first 3 promoted rows ---")
        for row in promoted[:3]:
            for k, v in row.items():
                print(f"  {k}: {str(v)[:100]}")
            print()
        print("Dry run complete. No files written.")
        return 0

    if not promoted:
        print("Nothing to promote. Golden dataset unchanged.")
        return 0

    # Append promoted rows to the golden CSV (preserving existing rows).
    with golden_output_path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=GOLDEN_FIELDNAMES)
        # Write header only if the file is empty.
        if golden_output_path.stat().st_size == 0:
            writer.writeheader()
        writer.writerows(promoted)

    print(f"\nWrote {len(promoted)} promoted rows to {golden_output_path}")
    print(f"Golden dataset now contains {len(golden_rows) + len(promoted)} rows.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
