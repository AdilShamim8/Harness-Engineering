"""Tests for retry and timeout control."""

from harness.retry import FlakyOperation, NotRetryable, RetryController, TimeoutError_


def test_flaky_then_success_retries():
    flaky = FlakyOperation(fail_times=2)
    controller = RetryController(max_attempts=3, base_delay=0.0)
    outcome = controller.with_retries(flaky)
    assert outcome.ok
    assert outcome.attempts == 3
    assert outcome.result == {"ok": True, "call": 3}


def test_retry_gives_up_after_attempts():
    flaky = FlakyOperation(fail_times=99)
    controller = RetryController(max_attempts=3, base_delay=0.0)
    outcome = controller.with_retries(flaky)
    assert not outcome.ok
    assert outcome.attempts == 3
    assert "simulated transient failure" in outcome.error


def test_non_idempotent_operations_get_one_attempt():
    flaky = FlakyOperation(fail_times=1)
    controller = RetryController(max_attempts=5, base_delay=0.0)
    outcome = controller.with_retries(flaky, idempotent=False)
    assert not outcome.ok
    assert outcome.attempts == 1
    assert "not retryable" in outcome.error


def test_should_retry_filter():
    flaky = FlakyOperation(fail_times=5, exception=ValueError("fatal"))
    controller = RetryController(max_attempts=5, base_delay=0.0)
    outcome = controller.with_retries(
        flaky, should_retry=lambda err: isinstance(err, RuntimeError)
    )
    assert not outcome.ok  # ValueError is not retryable
    assert outcome.attempts == 1


def test_timeout_error_carries_elapsed():
    err = TimeoutError_("tool exceeded deadline", elapsed=0.42)
    assert err.elapsed == 0.42
    assert issubclass(TimeoutError_, TimeoutError)


def test_not_retryable_marker_exists():
    assert issubclass(NotRetryable, RuntimeError)
