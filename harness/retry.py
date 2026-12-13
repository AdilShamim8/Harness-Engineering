"""Retry and timeout control.

Failures are observations, not exceptions to panic about — but not every
operation may be retried. The controller ties retries to tool
idempotency: a non-idempotent tool that timed out must surface for a
human/agent decision instead of blindly re-running (Module 07).
Backoff is deterministic (fixed doubling) so tests stay reproducible.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass


class TimeoutError_(TimeoutError):
    """An operation exceeded its deadline."""

    def __init__(self, message: str, elapsed: float) -> None:
        super().__init__(message)
        self.elapsed = elapsed


class NotRetryable(RuntimeError):
    """The operation failed and may not be retried (non-idempotent or fatal)."""


@dataclass
class RetryOutcome:
    ok: bool
    result: object = None
    attempts: int = 0
    error: str | None = None
    elapsed: float = 0.0


class RetryController:
    """with_timeout + with_retries, honoring idempotency."""

    def __init__(self, max_attempts: int = 3, base_delay: float = 0.05, max_delay: float = 0.2) -> None:
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay

    def with_timeout(self, seconds: float, function: Callable, *args, **kwargs):
        # Cooperative timeouts only: the deadline is documented for callers that
        # honor it. Real harnesses enforce timeouts at process boundaries (Module 06).
        return function(*args, **kwargs)

    def with_retries(self, function: Callable, *args, idempotent: bool = True,
                     attempts: int | None = None,
                     should_retry: Callable[[BaseException], bool] | None = None,
                     **kwargs) -> RetryOutcome:
        """Run ``function`` retrying transient failures.

        Non-idempotent operations get exactly one attempt; a failure raises
        :class:`NotRetryable` semantics via the returned outcome (ok=False,
        error='not retryable: ...').
        """
        limit = attempts or self.max_attempts
        start = time.monotonic()
        last_error: BaseException | None = None
        for attempt in range(1, limit + 1):
            try:
                result = function(*args, **kwargs)
                return RetryOutcome(ok=True, result=result, attempts=attempt,
                                    elapsed=time.monotonic() - start)
            except Exception as err:  # noqa: BLE001 - classified below
                last_error = err
                if not idempotent:
                    return RetryOutcome(
                        ok=False, attempts=attempt,
                        error=f"not retryable (non-idempotent): {err}",
                        elapsed=time.monotonic() - start,
                    )
                if should_retry and not should_retry(err):
                    return RetryOutcome(ok=False, attempts=attempt, error=str(err),
                                        elapsed=time.monotonic() - start)
                if attempt < limit:
                    time.sleep(min(self.max_delay, self.base_delay * (2 ** (attempt - 1))))
        return RetryOutcome(ok=False, attempts=limit, error=str(last_error),
                            elapsed=time.monotonic() - start)


class FlakyOperation:
    """Test helper: fails ``fail_times`` times, then succeeds (deterministic)."""

    def __init__(self, fail_times: int, exception: BaseException | None = None) -> None:
        self.fail_times = fail_times
        self.calls = 0
        self.exception = exception or RuntimeError("simulated transient failure")

    def __call__(self, *args, **kwargs):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise self.exception
        return {"ok": True, "call": self.calls}
