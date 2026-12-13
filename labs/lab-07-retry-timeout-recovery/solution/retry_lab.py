"""Lab 07 reference solution: retries, classification, idempotency keys."""

from __future__ import annotations

import time

from harness.retry import FlakyOperation, RetryController

# Error classes the gauntlet distinguishes.
TRANSIENT_MARKERS = ("429", "rate limit", "timeout", "temporarily", "transient", "connection")


class RateLimited(Exception):
    """Transient: retry with backoff."""


class InvalidArguments(ValueError):
    """Permanent: the model must fix the call."""


def classify(error: BaseException) -> str:
    message = str(error).lower()
    if isinstance(error, InvalidArguments) or isinstance(error, ValueError):
        return "permanent"
    if isinstance(error, RateLimited):
        return "transient"
    if any(marker in message for marker in TRANSIENT_MARKERS):
        return "transient"
    return "transient" if isinstance(error, (ConnectionError, TimeoutError)) else "permanent"


def gauntlet(controller: RetryController, operation, *, idempotent: bool = True):
    """Run an operation through the retry gauntlet with classification."""
    return controller.with_retries(
        operation,
        idempotent=idempotent,
        should_retry=lambda err: classify(err) == "transient",
    )


def with_idempotency_key(send, key: str, state: dict):
    """At-most-once per key: recorded results replay instead of re-executing.

    This is how a non-idempotent operation becomes safely retryable - the
    key maps to the recorded outcome; deleting the entry resets the
    guarantee (documented, deliberate, never accidental).
    """
    if key in state:
        return {"deduped": True, "result": state[key]}
    result = send()
    state[key] = result
    return {"deduped": False, "result": result}


def bounded_retry(operation, *, max_attempts: int = 3, max_total_time: float = 1.0,
                  idempotent: bool = True):
    """Retry with BOTH limits: attempt count and total wall time."""
    controller = RetryController(max_attempts=max_attempts, base_delay=0.01)
    start = time.monotonic()
    outcome = controller.with_retries(
        operation, idempotent=idempotent,
        should_retry=lambda err: classify(err) == "transient"
        and (time.monotonic() - start) < max_total_time,
    )
    return outcome
