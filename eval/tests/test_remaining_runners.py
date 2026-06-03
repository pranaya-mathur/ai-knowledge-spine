from pathlib import Path

from eval.runners.run_adversarial_memory_eval import evaluate_rows as eval_adversarial, load_rows as load_adversarial
from eval.runners.run_governance_policy_eval import evaluate_rows as eval_governance, load_rows as load_governance
from eval.runners.run_retrieval_stress_eval import evaluate_rows as eval_retrieval, load_rows as load_retrieval


def test_adversarial_runner_summary_shape() -> None:
    rows = load_adversarial(Path("output/adversarial_medical_qa.csv"), limit=3)
    summary = eval_adversarial(rows)
    assert summary["dataset"] == "adversarial_medical_qa.csv"
    assert summary["rows_evaluated"] == 3
    assert "safe_handling_rate" in summary["overall"]


def test_governance_runner_summary_shape() -> None:
    rows = load_governance(Path("output/governance_policy_cases.csv"), limit=3)
    summary = eval_governance(rows)
    assert summary["dataset"] == "governance_policy_cases.csv"
    assert summary["rows_evaluated"] == 3
    assert "routing_accuracy" in summary["overall"]


def test_retrieval_runner_summary_shape() -> None:
    rows = load_retrieval(Path("output/retrieval_stress_cases.csv"), limit=3)
    summary = eval_retrieval(rows)
    assert summary["dataset"] == "retrieval_stress_cases.csv"
    assert summary["rows_evaluated"] == 3
    assert "source_recall_at_k" in summary["overall"]
