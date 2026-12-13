"""Lab 12 tests: routing, cost per success, the human-triage trap."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "solution"))
from routing import HUMAN_TRIAGE_USD, PRICES, route, run_config  # noqa: E402

# easy: short, high success; hard: long, low success on the small model
TASKS = (
    [{"id": f"e{index}", "length_tokens": 1200, "domain": "simple",
      "prompt_tokens": 1500, "completion_tokens": 300, "succeeds": True}
     for index in range(8)]
    + [{"id": f"h{index}", "length_tokens": 4200, "domain": "complex",
        "prompt_tokens": 4200, "completion_tokens": 900, "succeeds": True}
       for index in range(2)]
)


def small_model(task):
    return "small-hosted"


def strong_model(task):
    return "frontier-hosted"


def routed_model(task):
    return route(task)


def test_route_easy_goes_cheap_hard_goes_strong():
    assert route(TASKS[0]) == "small-hosted"
    assert route(TASKS[8]) == "frontier-hosted"


def test_cost_accounting_bills_every_task():
    outcome = run_config(strong_model, TASKS)
    assert outcome["attempts"] == 10
    assert outcome["successes"] == 10
    assert outcome["spend_usd"] > 0
    assert outcome["cost_per_success"] > 0


def test_human_triage_changes_the_ranking():
    # All tasks succeed -> no failure term:
    passing = run_config(strong_model, TASKS)
    # Simulate the hard tasks failing on the cheap model (human triage applies):
    failing_hard = [dict(task) for task in TASKS]
    for task in failing_hard:
        if task["domain"] == "complex":
            task["succeeds"] = task["domain"] != "complex"  # hard tasks fail on cheap
    cheap = run_config(small_model, failing_hard)
    router = run_config(routed_model, TASKS)

    # per-success (no human term), cheap looks cheapest:
    assert cheap["cost_per_success"] < router["cost_per_success"]
    # with the human term, the router wins:
    assert router["tco_per_success"] < cheap["tco_per_success"]
    assert HUMAN_TRIAGE_USD > 0  # the term that flips the ranking
