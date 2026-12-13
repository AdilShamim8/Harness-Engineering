"""Tests for token and cost accounting."""

from harness.accounting import DEFAULT_PRICES, Ledger, cost_per_success
from harness.providers import TokenUsage


def test_ledger_accumulates_usage():
    ledger = Ledger(task_id="t")
    ledger.record("mock-model-v1", TokenUsage(prompt_tokens=10, completion_tokens=5))
    ledger.record("mock-model-v1", TokenUsage(prompt_tokens=20, completion_tokens=5))
    assert ledger.total_tokens == 40
    assert ledger.total_calls == 2


def test_mock_model_costs_nothing():
    ledger = Ledger(task_id="t")
    ledger.record("mock-model-v1", TokenUsage(100, 100))
    assert ledger.cost_usd() == 0.0


def test_hosted_price_math():
    ledger = Ledger(task_id="t")
    ledger.record("frontier-hosted", TokenUsage(prompt_tokens=1000, completion_tokens=1000))
    expected = (1000 / 1000) * 3.00 + (1000 / 1000) * 15.00
    assert ledger.cost_usd() == round(expected, 6)


def test_unknown_model_priced_at_zero():
    ledger = Ledger(task_id="t")
    ledger.record("mystery", TokenUsage(10, 10))
    assert ledger.cost_usd() == 0.0


def test_summary_shape():
    ledger = Ledger(task_id="t-42")
    ledger.record("mock-model-v1", TokenUsage(10, 5))
    summary = ledger.summary()
    assert summary["task_id"] == "t-42"
    assert summary["total_tokens"] == 15
    assert summary["by_model"]["mock-model-v1"]["calls"] == 1
    assert "cost_usd" in summary


def test_cost_per_success_handles_zero_successes():
    assert cost_per_success([], successes=0) == 0.0


def test_cost_per_success_divides_total():
    ledgers = []
    for _ in range(2):
        ledger = Ledger(task_id="t")
        ledger.record("frontier-hosted", TokenUsage(1000, 1000))  # $18 each
        ledgers.append(ledger)
    assert cost_per_success(ledgers, successes=2) == 18.0


def test_default_prices_are_labeled_examples():
    assert "mock-model-v1" in DEFAULT_PRICES
    assert DEFAULT_PRICES["mock-model-v1"] == (0.0, 0.0)
