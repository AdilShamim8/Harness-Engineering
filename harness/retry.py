"""Retry and timeout control.

Failures are observations, not exceptions to panic about — but not every
operation may be retried. The controller ties retries to tool idempotency:

* an idempotent operation that fails transiently is retried, with fixed
  doubling backoff (deterministic, so traces stay reproducible);
* a non-idempotent operation gets exactly one attempt: a failure surfaces
  for a decision instead of being re-run (a retried ``send_email`` is two
  emails);
* a call that times out has an *unknown outcome* when it is not
  idempotent, because the abandoned work may still finish
  (:mod:`harness.timeouts`). The outcome says so, and the recovery state
  refuses to repeat the call until someone settles it.

A per-call ``call_timeout`` stops the *waiting*, never the work: the thread
that runs the handler is abandoned and keeps running. A handler that has to
be stopped needs a process boundary (Module 06).
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

from .timeouts import TimeoutError_, run_with_thread_deadline

__all__ = ["FlakyOperation", "NotRetryable", "RetryController", "RetryOutcome", "TimeoutError_"]

DEFAULT_CALL_TIMEOUT = 30.0  # seconds; a tool call that hangs must not hang the run


@dataclass
class RetryOutcome:
    ok: bool
    result: object = None
    attempts: int = 0
    error: str | None = None
    elapsed: float = 0.0
    outcome_unknown: bool = False  # a non-idempotent call timed out: its effect may or may not have happened


class NotRetryable(RuntimeError):
    """The operation failed and may not be retried (non-idempotent or fatal)."""


class RetryController:
    """Runs an operation under an optional per-call timeout, retrying only
    what is safe to retry. ``call_timeout`` is ``None`` for no limit."""

    def __init__(self, max_attempts: int = 3, base_delay: float = 0.05, max_delay: float = 0.2,
                 call_timeout: float | None = DEFAULT_CALL_TIMEOUT) -> None:
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.call_timeout = call_timeout

    def with_retries(self, function: Callable, *args, idempotent: bool = True,
                     attempts: int | None = None,
                     should_retry: Callable[[BaseException], bool] | None = None,
                     timeout: float | None = None, **kwargs) -> RetryOutcome:
        """Run ``function`` retrying transient failures.

        ``timeout`` (default: the controller's ``call_timeout``) bounds how
        long each attempt is waited for. A timed-out idempotent operation is
        retried; a timed-out non-idempotent one is reported with
        ``outcome_unknown=True`` and is never retried.
        """
        limit = attempts or self.max_attempts
        wait = timeout if timeout is not None else self.call_timeout
        start = time.monotonic()
        last_error: BaseException | None = None
        for attempt in range(1, limit + 1):
            try:
                result = (function(*args, **kwargs) if wait is None
                          else run_with_thread_deadline(wait, function, *args, **kwargs))
                return RetryOutcome(ok=True, result=result, attempts=attempt,
                                    elapsed=time.monotonic() - start)
            except TimeoutError_ as err:
                last_error = err
                if not idempotent:
                    return RetryOutcome(
                        ok=False, attempts=attempt, outcome_unknown=True,
                        error=(f"timed out after {wait:g}s and may still have taken effect; "
                               "not retried: the operation is not idempotent"),
                        elapsed=time.monotonic() - start,
                    )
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
