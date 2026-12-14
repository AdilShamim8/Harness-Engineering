#!/usr/bin/env python3
"""Module 07 example: four ways to time out one hanging call, and a fifth.

The same operation — "render the quarterly report", which pauses between
three steps — runs under each timeout mechanism in MiniHarness. Each name
says what that mechanism can stop, and the output shows it:

  Deadline                  cooperative: stops the operation only where it asks
  run_with_thread_deadline  the caller stops waiting; the work keeps going
  run_with_process_deadline the work is killed where it stands
  with_timeout_async        cancelled at its next await; cleanup runs
  urlopen(timeout=...)      a network timeout bounds the waiting, not the work

The example also shows the call no in-process timeout can interrupt (a C
call that holds the GIL) and what the retry controller does with a step
that timed out. The network part talks to a server on 127.0.0.1 only.

Run from the repository root:
    python chapters/module-07/examples/timeouts.py
"""

import asyncio
import re
import shutil
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from harness.retry import RetryController  # noqa: E402
from harness.timeouts import (  # noqa: E402
    Deadline,
    TimeoutError_,
    run_with_process_deadline,
    run_with_thread_deadline,
    with_timeout_async,
)

STEPS = ("columns", "rows", "chart")
PAUSE = 0.1


def note(log: str, line: str) -> None:
    """Record finished work immediately: a timeout cannot take this back."""
    with open(log, "a", encoding="utf-8") as handle:
        handle.write(line + "\n")


def render_report(log: str, deadline: Deadline | None = None, pause: float = PAUSE) -> str:
    """Three steps with a pause after each. ``deadline`` is optional: an
    operation that never asks it cannot be stopped by it."""
    for step in STEPS:
        if deadline is not None:
            deadline.check(f"rendering {step}")
        note(log, step)
        time.sleep(pause)
    return "report ready"


async def render_report_async(log: str) -> str:
    try:
        for step in STEPS:
            note(log, step)
            await asyncio.sleep(PAUSE)
        return "report ready"
    finally:
        note(log, "cleanup ran")


def backtracking() -> bool:
    """A regular expression with catastrophic backtracking: the engine holds
    the GIL until it finishes."""
    return re.fullmatch(r"(a+)+$", "a" * 24 + "!") is not None


class SlowReportHandler(BaseHTTPRequestHandler):
    """Answers after one second of 'work', and records that it finished."""

    finished: list[float] = []

    def do_GET(self) -> None:
        time.sleep(1.0)
        SlowReportHandler.finished.append(time.monotonic())
        try:
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"report ready")
        except BrokenPipeError:
            pass  # the client stopped waiting; the work was done anyway

    def log_message(self, *args) -> None:
        pass


def section(title: str) -> None:
    print(f"\n--- {title} ---")


def done(log: str) -> list[str]:
    path = Path(log)
    return path.read_text(encoding="utf-8").splitlines() if path.exists() else []


def cooperative(log: str) -> None:
    section("1. Deadline: cooperative, it stops the operation only where it asks")
    start = time.monotonic()
    try:
        render_report(log, Deadline(0.15))
    except TimeoutError_ as err:
        print(f"the operation stopped itself after {time.monotonic() - start:.2f}s: {err}")
    print(f"steps finished: {done(log)}")
    print("A call that never asks deadline.check() runs to the end: a cooperative")
    print("deadline is a protocol between two pieces of your own code, not enforcement.")


def thread_deadline(log: str) -> None:
    section("2. run_with_thread_deadline: the caller stops waiting, the work does not")
    start = time.monotonic()
    try:
        run_with_thread_deadline(0.15, render_report, log)
    except TimeoutError_ as err:
        print(f"the caller is back after {time.monotonic() - start:.2f}s: {err}")
    print(f"steps finished when the caller returned: {done(log)}")
    time.sleep(0.4)
    print(f"steps finished 0.4s later: {done(log)}  <- the abandoned worker kept going")


def process_deadline(log: str) -> None:
    section("3. run_with_process_deadline: the work is killed where it stands")
    start = time.monotonic()
    try:
        # longer pauses: the kill lands between steps, whatever the process start costs
        run_with_process_deadline(0.5, render_report, log, pause=0.4)
    except TimeoutError_ as err:
        print(f"the caller is back after {time.monotonic() - start:.2f}s: {err}")
    print(f"steps finished: {done(log)}")
    time.sleep(0.5)
    print(f"steps finished 0.5s later: {done(log)}  <- nothing more happened")
    print("A kill is not a rollback: the steps that finished stay finished. It costs a")
    print("process start, and the function and its arguments must be picklable.")


def async_cancel(log: str) -> None:
    section("4. with_timeout_async: cancelled at its next await, cleanup runs")

    async def scenario() -> None:
        start = time.monotonic()
        try:
            await with_timeout_async(0.15, render_report_async(log))
        except TimeoutError_ as err:
            print(f"the coroutine was cancelled after {time.monotonic() - start:.2f}s: {err}")

    asyncio.run(scenario())
    print(f"log: {done(log)}")


def network_timeout() -> None:
    section("5. A network timeout bounds the waiting, not the server's work")
    server = HTTPServer(("127.0.0.1", 0), SlowReportHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_address[1]}/report"
    start = time.monotonic()
    try:
        urllib.request.urlopen(url, timeout=0.2).read()
    except (TimeoutError, urllib.error.URLError) as err:
        print(f"the client gave up after {time.monotonic() - start:.2f}s: {err}")
    time.sleep(1.2)
    print(f"the server finished the request anyway: {bool(SlowReportHandler.finished)}")
    print("For a non-idempotent request (POST /charge) the outcome is unknown, so it is")
    print("not retried until someone checks whether the charge happened.")
    server.shutdown()
    server.server_close()


def gil_holding_call() -> None:
    section("6. A call that holds the GIL: no in-process timeout can interrupt it")
    start = time.monotonic()
    try:
        run_with_thread_deadline(0.1, backtracking)
        print(f"thread deadline 0.1s: no exception. The caller got the result after "
              f"{time.monotonic() - start:.2f}s")
    except TimeoutError_ as err:
        print(f"thread deadline 0.1s: raised only after {time.monotonic() - start:.2f}s: {err}")
    print("The regex engine holds the GIL until it finishes, so the waiting thread cannot")
    print("even wake up to raise. A thread deadline is only as prompt as the GIL allows;")
    print("the caller was blocked for the whole call either way. Behind a process boundary:")
    start = time.monotonic()
    try:
        run_with_process_deadline(0.5, backtracking)
    except TimeoutError_ as err:
        print(f"the caller is back after {time.monotonic() - start:.2f}s: {err}")


def retry_decision() -> None:
    section("7. The retry controller: retry what is safe, never guess about the rest")

    def hanging_once() -> dict:
        hanging_once.calls += 1
        time.sleep(0.2 if hanging_once.calls == 1 else 0)
        return {"ok": True}

    hanging_once.calls = 0
    controller = RetryController(base_delay=0.0, call_timeout=0.05)
    outcome = controller.with_retries(hanging_once)
    print(f"idempotent step:      ok={outcome.ok} attempts={outcome.attempts}")
    hanging_once.calls = 0
    outcome = controller.with_retries(hanging_once, idempotent=False)
    print(f"non-idempotent step:  ok={outcome.ok} attempts={outcome.attempts} "
          f"outcome_unknown={outcome.outcome_unknown}")
    print(f"  {outcome.error}")


def main() -> None:
    work = Path(tempfile.mkdtemp(prefix="miniharness-timeouts-"))
    try:
        cooperative(str(work / "cooperative.log"))
        thread_deadline(str(work / "thread.log"))
        process_deadline(str(work / "process.log"))
        async_cancel(str(work / "async.log"))
        network_timeout()
        gil_holding_call()
        retry_decision()
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print("\nTakeaway: name a timeout by what it stops. Only a process boundary stops")
    print("a synchronous call; a thread or network timeout stops the waiting, so a")
    print("timed-out side effect has an unknown outcome and is never retried blindly.")


if __name__ == "__main__":
    main()
