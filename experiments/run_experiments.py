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
from harness.evalrun import EvaluationRunner, HarnessConfig, TaskSuite  # noqa: E402
from harness.spec import TaskSpec  # noqa: E402


RESULTS = Path(__file__).parent / "results"


def main() -> int:
    suite = TaskSuite(
        name="same-model-different-harness",
        origin="synthetic (offline, deterministic mock model)",
        tasks=make_tasks(),
        notes="Two task shapes: honest-write (scripted agent works), "
              "lazy-write (scripted agent claims without doing). Variant A "
              "runs criteria-stripped tasks: a minimal loop has no verifier, "
              "so it ACCEPTS the lazy claim - the naive-100% trap.",
    )
    # Variant A (minimal loop) has no verification: it runs plain prompts.
    stripped = TaskSuite(
        name=suite.name + "-bare",
        origin=suite.origin,
        tasks=[TaskSpec(task_id=task.task_id, prompt=task.prompt, criteria=[], max_turns=task.max_turns)
               for task in suite.tasks],
    )
    bare_tasks = stripped
    configs = [
        HarnessConfig(name=name, description=description,
                      factory=lambda name=name: build(name, suite.tasks[0]))
        for name, description in VARIANTS.items()
    ]
    # NOTE: variant A (minimal loop) has no verifier: it runs the
    # criteria-stripped suite and therefore ACCEPTS the lazy claim -
    # the naive-100% trap this experiment demonstrates.
    runner = EvaluationRunner()
    report_a = runner.run([configs[0]], stripped, trials=TRIALS)
    report_rest = runner.run(configs[1:], suite, trials=TRIALS)
    report = report_a
    report.records.extend(report_rest.records)
    report.metrics = sorted(report_a.metrics + report_rest.metrics,
                            key=lambda item: item.config)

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