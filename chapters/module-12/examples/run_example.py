#!/usr/bin/env python3
"""Module 12 example: the economics of routing, computed.

Three configurations run the same mixed task set (easy + hard tasks):
  - 'strong-only': strong model for everything
  - 'cheap-only': cheap model for everything
  - 'router': cheap for easy, strong for hard
Per-model success rates differ, and every final failure costs a human
triage (priced in). Read the per-SUCCESS and total-cost columns.

Prices are labeled illustrative teaching values (record prices with
dates from your provider before drawing real conclusions).

Run from the repository root:
    python chapters/module-12/examples/run_example.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from harness.accounting import Ledger, cost_per_success  # noqa: E402
from harness.providers import TokenUsage  # noqa: E402

PRICES = {
    "small-hosted": (0.15, 0.60),      # per 1k tokens (in, out) - illustrative
    "frontier-hosted": (0.30, 1.50),    # illustrative
}
HUMAN_TRIAGE_USD = 5.00                  # per finally-failed task

# (segment, tasks, prompt_toks, completion_toks, success: {model: rate})
SEGMENTS = [
    ("easy", 800, 1500, 300, {"small-hosted": 0.95, "frontier-hosted": 0.98}),
    ("hard", 200, 4200, 900, {"small-hosted": 0.30, "frontier-hosted": 0.85}),
]


def run_config(name: str, model_for: dict) -> None:
    ledgers: list[Ledger] = []
    successes = 0
    failures = 0
    for segment, tasks, prompt_toks, completion_toks, rates in SEGMENTS:
        model = model_for[segment]
        rate = rates[model]
        for index in range(tasks):
            ledger = Ledger(task_id=f"{name}-{segment}-{index}")
            ledger.record(model, TokenUsage(prompt_toks, completion_toks))
            ledgers.append(ledger)
            if index < int(tasks * rate):
                successes += 1
            else:
                failures += 1
    spend = sum(ledger.cost_usd(PRICES) for ledger in ledgers)
    tco = spend + failures * HUMAN_TRIAGE_USD
    per_success = cost_per_success(ledgers, successes, PRICES)
    print(f"{name:12s} successes={successes:4d} failures={failures:4d} "
          f"spend=${spend:8.2f}  per-SUCCESS={dollars(per_success)}  "
          f"with human triage={dollars(tco / successes if successes else None)}")


def dollars(value: float | None) -> str:
    """A cost per success, or 'undefined' when no task succeeded."""
    return "undefined" if value is None else f"${value:.4f}"


def retry_spiral() -> None:
    """A task shape that always fails, retried 4 times - priced."""
    ledgers = [Ledger(task_id="spiral") for _ in range(4)]
    for ledger in ledgers:
        ledger.record("frontier-hosted", TokenUsage(4200, 900))
    spend = sum(ledger.cost_usd(PRICES) for ledger in ledgers)
    print(f"\nretry spiral (always-failing task, 4 attempts): ${spend:.2f} spent, "
          f"0 successes - plus the human who finally looks at it")
    print(f"cost per success: {dollars(cost_per_success(ledgers, 0, PRICES))} "
          "(the spend is real; the ratio does not exist)")
    print("caps + escalation after failure 1 would have saved 75% of the spend.")


def main() -> None:
    print(f"illustrative prices per 1k tokens: {PRICES}")
    print(f"human triage per finally-failed task: ${HUMAN_TRIAGE_USD:.2f}")
    print("task set: 800 easy + 200 hard tasks\n")
    run_config("strong-only", {"easy": "frontier-hosted", "hard": "frontier-hosted"})
    run_config("cheap-only", {"easy": "small-hosted", "hard": "small-hosted"})
    run_config("router", {"easy": "small-hosted", "hard": "frontier-hosted"})
    print("\ncheap-only looks cheapest per success - until its 180 hard-segment")
    print("failures are priced in. With human triage, the router wins overall.")
    print("And strong-only costs ~47% more spend for ~2% more successes.\n")
    retry_spiral()
    print("\nTakeaway: economics is per-segment, per-outcome accounting with")
    print("EVERY term billed - spend, retries, verification, human minutes.")


if __name__ == "__main__":
    main()
