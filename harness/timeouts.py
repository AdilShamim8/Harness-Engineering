"""Timeouts: four mechanisms, named for what each one can actually stop.

A timeout is only as good as its power to *stop* the work. These differ
exactly there:

* :class:`Deadline` is **cooperative**. The operation calls ``check()``
  between units of work and receives :class:`TimeoutError_`. It stops
  nothing that does not ask — a protocol, not enforcement.
* :func:`run_with_thread_deadline`: **the caller stops waiting; the work does
  not stop.** Python threads cannot be killed, so the abandoned worker runs
  to completion and its side effects still happen. The deadline is also only
  as prompt as the GIL allows: while the worker holds the GIL (a long C
  call) the caller cannot wake up, and if the worker has finished by then
  its result comes back late, with no exception.
* :func:`run_with_process_deadline`: **the work stops.** The operation runs
  in a child process that is killed at the deadline. This is the only
  mechanism here that interrupts a synchronous call. It costs a process
  start, and the function, its arguments and its result must be able to
  cross a process boundary (be picklable). What the operation already did
  is not undone.
* :func:`with_timeout_async`: the coroutine is **cancelled** at its next
  ``await`` and can clean up in ``finally``. A coroutine that never awaits
  is not interruptible.

A network timeout (the ``timeout`` of an HTTP request) is a fifth kind: it
bounds how long the caller waits for bytes and says nothing about whether
the server finished. For a non-idempotent operation, every timed-out call
therefore has an *unknown outcome* and must not be retried blindly
(:mod:`harness.retry` refuses; :mod:`harness.recovery` remembers).
"""

from __future__ import annotations

import asyncio
import multiprocessing
import pickle
import queue
import threading
import time
from collections.abc import Callable


class TimeoutError_(TimeoutError):
    """An operation exceeded its deadline. ``elapsed`` is measured, not assumed."""

    def __init__(self, message: str, elapsed: float) -> None:
        super().__init__(message)
        self.elapsed = elapsed


POLL_SECONDS = 0.05  # how often the process deadline checks on its worker


def _check_seconds(seconds: float) -> float:
    seconds = float(seconds)
    if seconds < 0:
        raise ValueError("a timeout must be zero or positive")
    return seconds


class Deadline:
    """A cooperative deadline the operation polls between units of work."""

    def __init__(self, seconds: float, clock: Callable[[], float] = time.monotonic) -> None:
        self.seconds = _check_seconds(seconds)
        self._clock = clock
        self._started = clock()

    @property
    def elapsed(self) -> float:
        return self._clock() - self._started

    @property
    def remaining(self) -> float:
        return max(0.0, self.seconds - self.elapsed)

    @property
    def expired(self) -> bool:
        return self.elapsed >= self.seconds

    def check(self, what: str = "operation") -> None:
        """Raise :class:`TimeoutError_` once the deadline has passed."""
        if self.expired:
            raise TimeoutError_(f"{what} exceeded its deadline of {self.seconds:g}s",
                                elapsed=self.elapsed)


def run_with_thread_deadline(seconds: float, function: Callable, *args, **kwargs):
    """Run ``function`` in a worker thread and stop waiting after ``seconds``.

    Returns the result, or re-raises the function's exception. When the
    deadline passes first, raises :class:`TimeoutError_` — but the worker is
    *abandoned, not stopped*: it keeps running and its effects still happen.

    The deadline can only be honored when the caller can get the GIL back.
    A worker that holds the GIL (a long C call, such as a backtracking
    regular expression) keeps the caller waiting until it finishes; if it has
    finished by then, its result is returned late and no exception is raised.
    :meth:`concurrent.futures.Future.result` with a timeout behaves the same
    way. Only a process deadline is not subject to this.
    """
    _check_seconds(seconds)
    outcome: dict = {}

    def worker() -> None:
        try:
            outcome["value"] = function(*args, **kwargs)
        except BaseException as err:  # noqa: BLE001 - handed back to the caller
            outcome["error"] = err

    thread = threading.Thread(target=worker, name="miniharness-timeout", daemon=True)
    thread.start()
    thread.join(seconds)
    if thread.is_alive():
        raise TimeoutError_(
            f"timed out after {seconds:g}s; the worker thread is abandoned and still running",
            elapsed=seconds,
        )
    if "error" in outcome:
        raise outcome["error"]
    return outcome.get("value")


def _child(queue_, function: Callable, args: tuple, kwargs: dict) -> None:
    """Body of the worker process (started with the ``spawn`` method)."""
    try:
        queue_.put(("value", function(*args, **kwargs)))
    except BaseException as err:  # noqa: BLE001 - carried back to the parent
        try:
            queue_.put(("error", err))
        except Exception:  # noqa: BLE001 - the error itself could not be pickled
            queue_.put(("error", RuntimeError(f"{type(err).__name__}: {err}")))


def run_with_process_deadline(seconds: float, function: Callable, *args, **kwargs):
    """Run ``function`` in a fresh process and kill that process at the deadline.

    The only mechanism here that stops a synchronous call. Work the process
    finished before it was killed stays done. ``function`` must be
    importable (a module-level function, not a lambda or a closure) and the
    arguments and the return value must be picklable, because the call
    crosses a process boundary.
    """
    seconds = _check_seconds(seconds)
    context = multiprocessing.get_context("spawn")
    results: queue.Queue = context.Queue()
    process = context.Process(target=_child, args=(results, function, args, kwargs), daemon=True)
    expires = time.monotonic() + seconds  # starting the process counts against the deadline
    try:
        process.start()
    except (pickle.PicklingError, TypeError, AttributeError) as err:
        raise TypeError(
            "run_with_process_deadline needs an importable function with picklable "
            f"arguments (the call crosses a process boundary): {err}"
        ) from err
    try:
        while True:
            left = expires - time.monotonic()
            if left <= 0:
                raise TimeoutError_(
                    f"timed out after {seconds:g}s; the worker process was killed",
                    elapsed=seconds,
                ) from None
            try:
                kind, payload = results.get(timeout=min(left, POLL_SECONDS))
                break
            except queue.Empty:
                if process.is_alive():
                    continue
                try:  # the result may have been flushed just as the process exited
                    kind, payload = results.get(timeout=POLL_SECONDS * 5)
                    break
                except queue.Empty:
                    raise RuntimeError(
                        "worker process exited with code "
                        f"{process.exitcode} before returning a result"
                    ) from None
    except BaseException:
        if process.is_alive():
            process.kill()
        raise
    finally:
        process.join()
        results.close()
    if kind == "error":
        raise payload
    return payload


async def with_timeout_async(seconds: float, awaitable):
    """Await ``awaitable``, cancelling it when the deadline passes.

    Cancellation is delivered at the coroutine's next ``await``, so its
    ``finally`` blocks run. Raises :class:`TimeoutError_` when this deadline
    cancelled the coroutine; a timeout the coroutine raised itself passes
    through unchanged.
    """
    seconds = _check_seconds(seconds)
    task = asyncio.ensure_future(awaitable)
    try:
        return await asyncio.wait_for(task, timeout=seconds)
    except TimeoutError:
        if not task.cancelled():
            raise  # the coroutine's own timeout, not this deadline
        raise TimeoutError_(
            f"cancelled after {seconds:g}s, at its next await", elapsed=seconds
        ) from None
