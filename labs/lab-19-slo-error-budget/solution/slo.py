"""Lab 19 — SLOs and error budgets computed from real experiment data.

Every number is derived from experiments/results/raw.jsonl — the executed
run records of the Same Model, Different Harness suite (45 runs: 5
configs x 3 tasks x 3 trials, deterministic mock model). Read-only.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "experiments" / "results" / "raw.jsonl"


@dataclass
class RunRecord:
    config: str
    task: str
    trial: int
    success: bool          # the EXTERNAL evaluator's verdict — the only success notion
    agent_reported: bool   # the agent's claim, kept separate on purpose
    duration_ms: float
    tokens: int
    cost_usd: float


def load_records() -> list[RunRecord]:
    records = []
    for line in RAW.read_text(encoding="utf-8").splitlines():
        data = json.loads(line)
        records.append(RunRecord(
            config=data["config"], task=data["task"], trial=data["trial"],
            success=data["success"], agent_reported=data["agent_reported"],
            duration_ms=data.get("duration_ms") or 0.0,
            tokens=data.get("tokens") or 0, cost_usd=data.get("cost_usd") or 0.0,
        ))
    return records


def verified_success_rate(records: list[RunRecord]) -> float:
    """Fraction of runs the EXTERNAL evaluator passed. Never the agent's
    claim — an SLO on agent-reported success rewards lying."""
    return sum(1 for r in records if r.success) / len(records)


def false_completion_rate(records: list[RunRecord]) -> float:
    """Fraction where the agent claimed completion but verification failed.
    The honesty signal: high means the self-report cannot be trusted."""
    claims = sum(1 for r in records if r.agent_reported)
    false_claims = sum(1 for r in records if r.agent_reported and not r.success)
    return false_claims / claims if claims else 0.0


def p95_latency_ms(records: list[RunRecord]) -> float:
    sorted_latencies = sorted(r.duration_ms for r in records)
    index = max(0, round(0.95 * len(sorted_latencies)) - 1)
    return sorted_latencies[index]


def cost_per_success(records: list[RunRecord]) -> float | None:
    """Total cost over VERIFIED successes. None (undefined) when nothing
    succeeded — the spend is real, the ratio does not exist."""
    successes = sum(1 for r in records if r.success)
    if not successes:
        return None
    total = sum(r.cost_usd for r in records)
    return total / successes


@dataclass
class ErrorBudget:
    target: float
    runs: int
    allowed_failures: float
    actual_failures: int
    verdict: str  # "met" | "within-budget" | "exhausted"


def error_budget(target: float, records: list[RunRecord]) -> ErrorBudget:
    """The contract arithmetic: allowed failure fraction (1 - target),
    how much of it this window spent, and the burn verdict."""
    allowed = (1 - target) * len(records)
    failures = sum(1 for r in records if not r.success)
    if failures <= allowed:
        verdict = "met" if failures == 0 else "within-budget"
    else:
        verdict = "exhausted"
    return ErrorBudget(
        target=target, runs=len(records),
        allowed_failures=round(allowed, 4),
        actual_failures=failures, verdict=verdict,
    )


def slo_report(target: float = 2 / 3) -> dict:
    """The full report for the committed window: every metric plus the
    budget verdict. This is what Lab 19's README 'Expected behavior'
    numbers come from."""
    records = load_records()
    return {
        "runs": len(records),
        "verified_success_rate": round(verified_success_rate(records), 4),
        "false_completion_rate": round(false_completion_rate(records), 4),
        "p95_latency_ms": round(p95_latency_ms(records), 2),
        "cost_per_success_usd": cost_per_success(records),
        "error_budget": {
            "target": target,
            "allowed_failures": round((1 - target) * len(records), 4),
            "actual_failures": sum(1 for r in records if not r.success),
            "verdict": error_budget(target, records).verdict,
        },
    }


if __name__ == "__main__":
    print(json.dumps(slo_report(), indent=2))
