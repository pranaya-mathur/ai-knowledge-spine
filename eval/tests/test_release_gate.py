from pathlib import Path

from eval.runners.run_release_gate import DEFAULT_THRESHOLDS, load_thresholds


def test_release_gate_default_thresholds_shape() -> None:
    assert "golden_source_recall_at_k" in DEFAULT_THRESHOLDS
    assert DEFAULT_THRESHOLDS["golden_citation_precision"] == 0.5


def test_load_thresholds_from_missing_path_uses_defaults() -> None:
    thresholds = load_thresholds("")
    assert thresholds == DEFAULT_THRESHOLDS
