"""Lab 19 tests: SLO and error budget arithmetic over the real run records.

Six checks — the independent verification from the README. All numbers
come from experiments/results/raw.jsonl (45 executed runs)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "solution"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from slo import (  # noqa: E402
    RunRecord,
    cost_per_success,
    error_budget,
    false_completion_rate,
    load_records,
    p95_latency_ms,
    slo_report,
    verified_success_rate,
)


def test_verified_rate_comes_from_the_external_field_only():
    records = load_records()
    assert len(records) == 45
    # lazy-write fails all 15 of its runs by design; the other 30 succeed
    assert verified_success_rate(records) == 30 / 45
    # the agent CLAIMED completion on every run — including the 15 failures
    assert all(r.agent_reported for r in records)


def test_false_completion_rate_is_the_honesty_signal():
    records = load_records()
    # 15 claimed-but-failed runs (lazy-write) out of 45 claims
    assert false_completion_rate(records) == 15 / 45


def test_p95_latency_is_recorded_not_invented():
    records = load_records()
    p95 = p95_latency_ms(records)
    # mock model: single-digit milliseconds, measured per run in raw.jsonl
    assert 0 < p95 < 20


def test_cost_per_success_undefined_when_nothing_succeeds():
    # synthetic subset, clearly labeled: every run fails verification
    failing = [RunRecord("c", "t", i, False, True, 1.0, 10, 0.0)
               for i in range(3)]
    assert cost_per_success(failing) is None
    # and defined when something succeeds
    mixed = failing + [RunRecord("c", "t", 4, True, True, 1.0, 10, 0.06)]
    assert cost_per_success(mixed) == 0.06 / 1


def test_budget_at_honest_target_covers_the_known_failure_class():
    records = load_records()
    budget = error_budget(2 / 3, records)
    assert budget.allowed_failures == 15.0
    assert budget.actual_failures == 15
    assert budget.verdict == "within-budget"
    # the exact arithmetic the README promises (float-close: 1/3 is inexact)
    import math
    assert math.isclose((1 - 2 / 3) * 45, 15.0)


def test_break_step_absolute_target_is_instantly_exhausted():
    records = load_records()
    budget = error_budget(1.0, records)
    assert budget.allowed_failures == 0.0
    assert budget.actual_failures == 15
    assert budget.verdict == "exhausted"
    # one failure is enough — an unusable objective, that is the lesson


def test_slo_report_is_complete_and_consistent():
    report = slo_report()
    assert report["runs"] == 45
    assert report["verified_success_rate"] == round(30 / 45, 4)
    assert report["false_completion_rate"] == round(15 / 45, 4)
    assert report["cost_per_success_usd"] == 0.0  # mock pricing, defined:
    # exactly 30 verified successes exist
    assert report["error_budget"]["verdict"] == "within-budget"
