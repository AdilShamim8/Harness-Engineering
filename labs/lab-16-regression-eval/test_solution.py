"""Lab 16 tests: regression comparison with flip detection."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "solution"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from regression import compare, run_regression  # noqa: E402


def test_regression_run_collects_every_combo():
    report = run_regression(trials=2)
    assert len(report.records) == 2 * 2 * 2  # 2 configs x 2 tasks x 2 trials


def test_table_has_both_metric_families():
    outcome = compare(run_regression(trials=1))
    for _name, row in outcome["table"].items():
        assert "success_rate" in row
        assert "total_tokens" in row
        assert "cost_per_success_usd" in row


def test_lazy_agent_fails_verification_in_all_trials():
    report = run_regression(trials=2)
    lazy = [m for m in report.metrics if m.config == "baseline-lazy"][0]
    assert lazy.success_rate == 0.0  # the liar never passes artifact criteria


def test_honest_agent_passes():
    report = run_regression(trials=2)
    honest = [m for m in report.metrics if m.config == "baseline-honest"][0]
    assert honest.success_rate == 0.5  # passes its own task, fails the lazy task's file


def test_flips_listed_with_direction():
    outcome = compare(run_regression(trials=1))
    flips = outcome["flips"]
    assert flips["baseline-honest"]["honest"] is True
    assert flips["baseline-lazy"]["lazy"] is False
