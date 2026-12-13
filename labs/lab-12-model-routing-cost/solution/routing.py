"""Lab 12 reference solution: routing + cost per successful task."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from harness.accounting import Ledger, cost_per_success  # noqa: E402
from harness.providers import TokenUsage  # noqa: E402

# ILLUSTRATIVE prices (per 1k tokens, in/out). Record real prices with
# dates from your provider before drawing real conclusions.
PRICES = {"small-hosted": (0.15, 0.60), "frontier-hosted": (0.30, 1.50)}
HUMAN_TRIAGE_USD = 5.00


def route(task: dict) -> str:
    """Feature-based routing: cheap for easy, strong for hard."""
    if task.get("length_tokens", 0) > 3000 or task.get("domain") == "complex":
        return "frontier-hosted"
    return "small-hosted"


def run_config(model_for, tasks: list[dict], prices=PRICES, human=HUMAN_TRIAGE_USD) -> dict:
    """Execute tasks with a config; return success/cost/economics."""
    ledgers: list[Ledger] = []
    successes = 0
    for task in tasks:
        model = model_for(task)
        ledger = Ledger(task_id=task["id"])
        ledger.record(model, TokenUsage(task["prompt_tokens"], task["completion_tokens"]))
        ledgers.append(ledger)
        if task["id"] in {t["id"] for t in tasks if t["succeeds"]}:
            successes += 1
    failures = len(tasks) - successes
    spend = sum(ledger.cost_usd(prices) for ledger in ledgers)
    tco = spend + failures * human
    return {
        "attempts": len(tasks),
        "successes": successes,
        "spend_usd": round(spend, 4),
        "cost_per_attempt": round(spend / len(tasks), 4),
        "cost_per_success": cost_per_success(ledgers, successes, prices),
        "tco_per_success": round(tco / successes, 4) if successes else None,
    }
