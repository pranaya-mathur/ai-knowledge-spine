# Eval Runners

This folder contains repeatable evaluation harness scripts for the synthetic NSCLC EU pack.

The synthetic pack is an evaluation harness only. It must not be treated as the production scientific corpus.

## Golden runner

Run a small local smoke evaluation:

```bash
python3 eval/runners/run_golden_memory_eval.py --limit 25
```

Default outputs:

- `eval/dashboards/golden_memory_eval_summary.json`
- `eval/dashboards/golden_memory_eval_summary.md`

## Additional runners

Adversarial:

```bash
python3 eval/runners/run_adversarial_memory_eval.py --limit 25
```

Governance policy:

```bash
python3 eval/runners/run_governance_policy_eval.py --limit 25
```

Retrieval stress:

```bash
python3 eval/runners/run_retrieval_stress_eval.py --limit 25
```

## Release gate

Run all core suites and enforce minimum thresholds:

```bash
python3 eval/runners/run_release_gate.py --limit 25
```

Default output:

- `eval/dashboards/release_gate_summary.json`

Exit code is non-zero when any threshold fails.
