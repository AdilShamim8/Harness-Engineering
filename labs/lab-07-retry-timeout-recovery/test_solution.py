"""Lab 07 tests: retry gauntlet, classification, idempotency keys, bounds."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "solution"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from retry_lab import (  # noqa: E402
    InvalidArguments,
    RateLimited,
    bounded_retry,
    classify,
    gauntlet,
    with_idempotency_key,
)

from harness.retry import FlakyOperation, RetryController  # noqa: E402


def test_transient_failure_retries_to_success():
    flaky = FlakyOperation(fail_times=2)
    outcome = gauntlet(RetryController(max_attempts=3, base_delay=0.0), flaky)
    assert outcome.ok
    assert outcome.attempts == 3


def test_non_idempotent_gets_exactly_one_attempt():
    flaky = FlakyOperation(fail_times=1)
    outcome = gauntlet(RetryController(max_attempts=5, base_delay=0.0), flaky,
                       idempotent=False)
    assert not outcome.ok
    assert outcome.attempts == 1
    assert "not retryable" in outcome.error


def test_rate_limits_are_transient():
    assert classify(RateLimited("429 rate limit")) == "transient"
    assert classify(TimeoutError("connection timeout")) == "transient"


def test_schema_errors_are_permanent():
    assert classify(InvalidArguments("bad args")) == "permanent"
    assert classify(ValueError("missing required parameter")) == "permanent"


def test_permanent_errors_never_retry():
    calls = {"n": 0}

    def always_invalid():
        calls["n"] += 1
        raise InvalidArguments("parameter 'days' must be int")

    outcome = gauntlet(RetryController(max_attempts=5, base_delay=0.0), always_invalid)
    assert not outcome.ok
    assert calls["n"] == 1  # classification stopped the retry before attempt 2


def test_idempotency_key_dedupes_the_dupe():
    sent: list[str] = []
    state: dict = {}

    def send():
        sent.append("email-body")
        return {"message_id": "m-1"}

    first = with_idempotency_key(send, "key-1", state)
    second = with_idempotency_key(send, "key-1", state)  # the timeout-retry
    assert first["deduped"] is False
    assert second["deduped"] is True
    assert second["result"] == {"message_id": "m-1"}
    assert len(sent) == 1  # the email went out exactly once


def test_deleting_the_key_resets_the_guarantee():
    sent: list[str] = []
    state: dict = {}

    def send():
        sent.append("x")
        return {"message_id": "m-2"}

    with_idempotency_key(send, "k", state)
    state.pop("k")  # deliberate reset - what the key actually buys
    outcome = with_idempotency_key(send, "k", state)
    assert outcome["deduped"] is False
    assert len(sent) == 2


def test_bounded_retry_caps_attempts():
    flaky = FlakyOperation(fail_times=99)
    outcome = bounded_retry(flaky, max_attempts=3)
    assert not outcome.ok
    assert outcome.attempts == 3
