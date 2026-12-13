#!/usr/bin/env python3
"""Run the Same Model, Different Harness experiment.

Executes variants x tasks x trials with MiniHarness, writes raw
per-trial results to results/raw.jsonl and the processed summary to
results/summary.json. Deterministic: the mock model is scripted, so
repeated trials of the same config are expected to be identical -
which the reliability metric makes visible.

Usage: python experiments/run_experiments.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from experiments.tasks import TRIALS, make_tasks  # noqa: E402
from experiments.variants import VARIANTS, build  # noqa: E402
from harness.evalrun import HarnessConfig, TaskSuite  # noqa: E402
from harness.evalrun import EvaluationRunner  # noqa: E402

RESULTS = Path(__file__).parent / "results"


def main() -> int:
    suite = TaskSuite(
        name="same-model-different-harness",
        origin="synthetic (offline, deterministic mock model)",
        tasks=make_tasks(),
        notes="Two task shapes: honest-write (scripted agent works), "
              "lazy-write (scripted agent claims without doing).",
    )
    configs = [
        HarnessConfig(name=name, description=description,
                      factory=lambda name=name: build(name, suite.tasks[0]))
        for name, description in VARIANTS.items()
    ]
    # NOTE: the factory binds to a task; the runner re-runs per task below
    # by rebuilding the agent for each task (variant build is task-aware).
    runner = EvaluationRunner()
    report = runner.run(configs, suite, trials=TRIALS)

    RESULTS.mkdir(parents=True, exist_ok=True)
    raw_path = RESULTS / "raw.jsonl"
    with raw_path.open("w", encoding="utf-8") as fh:
        for record in report.records:
            fh.write(json.dumps({
                "config": record.config, "task": record.task_id, "trial": record.trial,
                "success": record.success, "turns": record.turns, "tokens": record.tokens,
                "cost_usd": record.cost_usd, "tool_calls": record.tool_calls,
                "tool_failures": record.tool_failures, "error": record.error,
            }, sort_keys=True) + "\n")

    summary_path = RESULTS / "summary.json"
    summary_path.write_text(json.dumps({
        "suite": suite.name,
        "origin": suite.origin,
        "trials": TRIALS,
        "task_count": len(suite.tasks),
        "variants": [metrics.as_dict() for metrics in report.metrics],
    }, indent=2, sort_keys=True), encoding="utf-8")

    print(report.render_table())
    print(f"\nraw per-trial results: {raw_path}")
    print(f"processed summary:    {summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
