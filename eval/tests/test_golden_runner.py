from pathlib import Path

from eval.runners.run_golden_memory_eval import evaluate_rows, load_rows


def test_golden_runner_generates_summary_for_small_subset() -> None:
    rows = load_rows(Path("output/golden_medical_qa.csv"), limit=3)
    summary = evaluate_rows(rows)

    assert summary["dataset"] == "golden_medical_qa.csv"
    assert summary["rows_evaluated"] == 3
    assert "overall" in summary
    assert "source_recall_at_k" in summary["overall"]
    assert "decision_counts" in summary
