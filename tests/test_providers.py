"""Tests for model providers: mock determinism, script coercion, network gate."""

import pytest

from harness.providers import HostedProvider, MockModel, ModelResponse, ScriptExhausted, TokenUsage


def test_mock_model_replays_script_in_order():
    model = MockModel(["first", "second"])
    assert model.complete([{"role": "user", "content": "hi"}]).text == "first"
    assert model.complete([{"role": "user", "content": "hi"}]).text == "second"


def test_mock_model_exhaustion_raises():
    model = MockModel(["only"])
    model.complete([])
    with pytest.raises(ScriptExhausted):
        model.complete([])


def test_mock_model_coerces_dicts_and_responses():
    model = MockModel([
        {"tool_calls": [{"name": "list_files", "arguments": {}}]},
        ModelResponse(text="done"),
    ])
    first = model.complete([])
    assert first.tool_calls[0].name == "list_files"
    assert first.finish_reason == "tool_calls"
    assert model.complete([]).text == "done"


def test_mock_usage_is_deterministic():
    model = MockModel(["answer"])
    usage = model.complete([{"role": "user", "content": "x" * 400}]).usage
    model_two = MockModel(["answer"])
    usage_two = model_two.complete([{"role": "user", "content": "x" * 400}]).usage
    assert usage == usage_two
    assert usage.total == usage.prompt_tokens + usage.completion_tokens


def test_mock_records_calls_for_inspection():
    model = MockModel(["ok"])
    model.complete([{"role": "user", "content": "hello"}])
    assert model.calls[0][0]["content"] == "hello"


def test_hosted_provider_is_gated_offline(monkeypatch):
    monkeypatch.delenv("HARNESS_ALLOW_NETWORK", raising=False)
    with pytest.raises(PermissionError):
        HostedProvider(base_url="https://example.invalid", model_name="test")


def test_hosted_provider_needs_env(monkeypatch):
    monkeypatch.setenv("HARNESS_ALLOW_NETWORK", "1")
    monkeypatch.delenv("HARNESS_MODEL_BASE_URL", raising=False)
    monkeypatch.delenv("HARNESS_MODEL_NAME", raising=False)
    with pytest.raises(ValueError):
        HostedProvider()


def test_token_usage_total():
    usage = TokenUsage(prompt_tokens=10, completion_tokens=5)
    assert usage.total == 15
