#!/usr/bin/env python3
"""Module 12 example: the economics of routing, computed.

Three configurations run the same mixed task set (easy + hard tasks):
  - 'strong-only': expensive model for everything
  - 'cheap-only': cheap model for everything
  - 'router': cheap for easy, strong for hard (perfect routing here)
We compute cost per ATTEMPT and cost per SUCCESSFUL task, plus a
miniature retry spiral, using MiniHarness's accounting helpers.

Prices are the labeled illustrative teaching values from
harness.accounting (update from your provider for real conclusions).

Run from the repository root:
    python chapters/module-12/examples/run_example.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from harness.accounting import DEFAULT_PRICES, Ledger, cost_per_success  # noqa: E402
from harness.providers import TokenUsage  # noqa: E402

# Illustrative per-task token usage measured per (segment, model).
# (segment, tasks, avg_prompt_tokens, avg_completion_tokens, success_rate)
SEGMENTS = [
    ("easy", 800, 1500, 300, 0.97),
    ("hard", 200, 4200, 900, 0.62),
]


def run_config(name: str, model_for: dict) -> None:
    ledgers: list[Ledger] = []
    successes = 0
    attempts = 0
    for segment, tasks, prompt_toks, completion_toks, rate in SEGMENTS:
        model = model_for[segment]
        input_price, output_price = DEFAULT_PRICES[model]
        for _ in range(tasks):
            ledger = Ledger(task_id=f"{name}-{segment}")
            ledger.record(model, TokenUsage(prompt_toks, completion_toks))
            ledgers.append(ledger)
            attempts += 1
            if _ < int(tasks * rate):
                successes += 1
    total_cost = sum(ledger.cost_usd() for ledger in ledgers)
    per_success = cost_per_success(ledgers, successes)
    print(f"{name:12s} attempts={attempts:4d} successes={successes:4d} "
          f"cost=${total_cost:8.2f}  per-attempt=${total_cost / attempts:.4f} "
          f"per-SUCCESS=${per_success:.4f}")


def retry_spiral() -> None:
    """A task shape that always fails, retried 4 times - priced."""
    ledgers = [Ledger(task_id="spiral") for _ in range(4)]
    for ledger in ledgers:
        ledger.record("frontier-hosted", TokenUsage(4200, 900))
    print(f"\nretry spiral (always-failing task, 4 attempts): "
          f"${sum(ledger.cost_usd() for ledger in ledgers):.2f} spent, "
          f"0 successes -> per-success = $0.00 (undefined; human takes over)")
    print("the real cost is the spend PLUS the human who finally looks at it.")


def main() -> None:
    print(f"prices (illustrative, {DEFAULT_PRICES}):")
    print("task set: 800 easy tasks (97% pass) + 200 hard tasks (62% pass)\n")
    run_config("strong-only", {"easy": "frontier-hosted", "hard": "frontier-hosted"})
    run_config("cheap-only", {"easy": "small-hosted", "hard": "small-hosted"})
    run_config("router", {"easy": "small-hosted", "hard": "frontier-hosted"})
    print("\nread the per-SUCCESS column, not per-attempt: the cheap-only")
    print("config looks cheap until its hard-segment failures are priced in.")
    retry_spiral()
    print("\nTakeaway: economics is per-segment, per-outcome accounting.")
    print("Cost per successful task - with retries, verification and human")
    print("minutes billed in - is the number that decides routing.")


if __name__ == "__main__":
    main()
