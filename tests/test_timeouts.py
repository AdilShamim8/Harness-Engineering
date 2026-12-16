"""Tests for the four timeout mechanisms and for what each one really stops.

Timing assertions are generous upper bounds: a mechanism must return long
before the abandoned work finishes, which holds on a slow machine too.
"""

import asyncio
import os
import re
import threading
import time

import pytest

from harness.agent import AgentHarness
from harness.checkpoints import CheckpointManager
from harness.context import ContextManager
from harness.events import EventLog, TickClock
from harness.executor import Executor
from harness.permissions import PermissionPolicy
from harness.planner import TemplatePlanner
from harness.providers import MockModel
from harness.recovery import RunRecovery, operation_signature
from harness.retry import RetryController
from harness.timeouts import (
    Deadline,
    TimeoutError_,
    run_with_process_deadline,
    run_with_thread_deadline,
    with_timeout_async,
)
from harness.tools import Tool, ToolRegistry

HANG = 1.0  # how long a "hanging" handler keeps running after being abandoned


# -- cooperative deadline ----------------------------------------------------------------


class Clock:
    def __init__(self, now: float = 0.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


def test_deadline_counts_down_on_the_clock_it_is_given():
    clock = Clock()
    deadline = Deadline(10, clock=clock)
    assert deadline.remaining == 10 and not deadline.expired
    deadline.check()  # time left: nothing happens
    clock.now = 9.5
    assert deadline.remaining == 0.5
    clock.now = 10.0
    assert deadline.expired and deadline.remaining == 0
    with pytest.raises(TimeoutError_) as caught:
        deadline.check("batch 4")
    assert str(caught.value) == "batch 4 exceeded its deadline of 10s"
    assert caught.value.elapsed == 10.0


def test_a_zero_deadline_is_already_expired():
    assert Deadline(0).expired
    with pytest.raises(ValueError):
        Deadline(-1)


def test_a_cooperative_worker_stops_at_the_deadline_it_polls():
    deadline = Deadline(0.05)
    batches = 0
    start = time.monotonic()
    with pytest.raises(TimeoutError_, match="batch exceeded"):
        for _ in range(100):
            deadline.check("batch")
            batches += 1
            time.sleep(0.01)
    assert 0.04 <= time.monotonic() - start < 0.5
    assert batches < 100


def test_a_deadline_cannot_stop_a_call_that_never_checks_it():
    deadline = Deadline(0.02)
    start = time.monotonic()
    time.sleep(0.08)  # a call that does not poll the deadline
    assert deadline.expired  # the deadline passed...
    assert time.monotonic() - start >= 0.08  # ...and it changed nothing about the call


# -- thread: the caller stops waiting, the work does not stop ---------------------------


def test_thread_deadline_returns_to_the_caller_and_abandons_the_worker():
    finished = threading.Event()

    def slow() -> None:
        time.sleep(HANG)
        finished.set()

    start = time.monotonic()
    with pytest.raises(TimeoutError_, match="abandoned and still running"):
        run_with_thread_deadline(0.05, slow)
    assert time.monotonic() - start < HANG * 0.75
    assert not finished.is_set()  # the caller is back; the work is not done
    assert finished.wait(HANG * 3)  # and the worker still finishes later


def test_thread_deadline_returns_results_and_reraises_errors():
    assert run_with_thread_deadline(1.0, pow, 2, 10) == 1024
    with pytest.raises(ValueError, match="invalid literal"):
        run_with_thread_deadline(1.0, int, "boom")
    with pytest.raises(ValueError, match="zero or positive"):
        run_with_thread_deadline(-1, pow, 2, 2)


# -- the limit of every in-process mechanism: a call that holds the GIL -----------------

BACKTRACKING = (r"(a+)+$", "a" * 24 + "!")  # about one second, all of it inside the C regex engine


def backtracking() -> bool:
    return re.fullmatch(*BACKTRACKING) is not None


def test_a_thread_deadline_cannot_wake_up_while_the_worker_holds_the_gil():
    start = time.monotonic()
    # No exception: the caller only gets control back once the worker has
    # finished, finds it done, and hands back the late result.
    assert run_with_thread_deadline(0.02, backtracking) is False
    assert time.monotonic() - start > 0.02  # the deadline passed without being honored


# -- process: the work is actually stopped -----------------------------------------------


def test_process_deadline_kills_the_work():
    start = time.monotonic()
    with pytest.raises(TimeoutError_, match="worker process was killed"):
        run_with_process_deadline(0.3, time.sleep, 30)
    assert time.monotonic() - start < 10


def test_process_deadline_returns_results_and_reports_a_crashed_worker(tmp_path):
    target = tmp_path / "report.txt"
    assert run_with_process_deadline(20.0, target.write_text, "done") == 4  # chars written
    assert target.read_text() == "done"
    with pytest.raises(RuntimeError, match="exited with code 7"):
        run_with_process_deadline(20.0, os._exit, 7)


def test_process_deadline_needs_a_function_that_crosses_a_process_boundary():
    with pytest.raises(TypeError, match="importable function"):
        run_with_process_deadline(20.0, lambda: 1)


def test_a_process_deadline_stops_a_call_that_holds_the_gil():
    start = time.monotonic()
    # Sized so the backtracking runs ~seconds even on fast machines: the
    # deadline is 0.5s and the work must be far beyond it, or the test
    # becomes an environment-dependent timing race (observed flaky on CI).
    with pytest.raises(TimeoutError_, match="worker process was killed"):
        run_with_process_deadline(0.5, re.fullmatch, r"(a+)+$", "a" * 30 + "!")
    assert time.monotonic() - start < 20


# -- async: cancelled at the next await, with cleanup -----------------------------------


def test_async_timeout_cancels_at_the_next_await_and_cleanup_runs():
    cleaned = []

    async def hanging() -> None:
        try:
            await asyncio.sleep(30)
        finally:
            cleaned.append(True)

    async def scenario() -> None:
        start = time.monotonic()
        with pytest.raises(TimeoutError_, match="cancelled"):
            await with_timeout_async(0.05, hanging())
        assert time.monotonic() - start < 1

    asyncio.run(scenario())
    assert cleaned == [True]


def test_async_timeout_returns_a_result_and_keeps_the_coroutines_own_errors():
    async def scenario() -> None:
        async def fine() -> int:
            await asyncio.sleep(0)
            return 7

        async def inner() -> None:
            raise asyncio.TimeoutError("inner timeout")

        assert await with_timeout_async(1.0, fine()) == 7
        with pytest.raises(TimeoutError, match="inner timeout"):
            await with_timeout_async(1.0, inner())

    asyncio.run(scenario())


# -- retry controller -------------------------------------------------------------------


def test_a_timed_out_idempotent_call_is_retried():
    calls = []

    def slow_once() -> dict:
        calls.append(1)
        time.sleep(0.2 if len(calls) == 1 else 0)
        return {"ok": True}

    outcome = RetryController(base_delay=0.0).with_retries(slow_once, timeout=0.05)
    assert outcome.ok and outcome.attempts == 2 and not outcome.outcome_unknown
    assert calls == [1, 1]


def test_a_timed_out_side_effect_is_not_retried_and_its_outcome_is_unknown():
    calls = []

    def slow_charge() -> dict:
        calls.append(1)
        time.sleep(0.2)
        return {"charged": True}

    controller = RetryController(base_delay=0.0, call_timeout=0.05)
    outcome = controller.with_retries(slow_charge, idempotent=False)
    assert not outcome.ok and outcome.attempts == 1 and outcome.outcome_unknown
    assert "may still have taken effect" in outcome.error
    assert calls == [1]


def test_without_a_call_timeout_a_slow_call_is_waited_for():
    assert RetryController(call_timeout=None).with_retries(time.sleep, 0.02).ok


def test_executor_marks_a_step_whose_outcome_is_unknown():
    registry = ToolRegistry()
    registry.register(Tool("charge", "charges a card (not idempotent)",
                           {"amount": {"type": "int", "required": True}},
                           lambda amount: time.sleep(0.2) or {"charged": amount},
                           idempotent=False, risky=True))
    plan = TemplatePlanner().plan("bill the card", hint_steps=[
        {"step_id": "charge", "description": "charge the card", "tool": "charge",
         "arguments": {"amount": 9}},
    ])
    report = Executor(registry, policy=PermissionPolicy.allow("charge", reason="test"),
                      retry=RetryController(call_timeout=0.05)).run_plan(plan)
    step = report.results[0]
    assert not step.ok and step.outcome_unknown and step.attempts == 1


# -- the agent loop ---------------------------------------------------------------------

SEND = {"tool_calls": [{"name": "send_email", "arguments": {"to": "a@example.com"}}]}
ARGUMENTS = {"to": "a@example.com"}


def mailbox(hang: float = HANG):
    """A non-idempotent tool whose first call hangs. It records every delivery,
    including the one made by a worker the harness has already abandoned."""
    delivered = []
    calls = []

    def send(to: str) -> dict:
        calls.append(1)
        time.sleep(hang if len(calls) == 1 else 0)
        delivered.append(to)
        return {"sent": True}

    tool = Tool("send_email", "sends mail (not idempotent)",
                {"to": {"type": "string", "required": True}}, send, idempotent=False, risky=True)
    return tool, delivered


def agent(script, tool, tool_timeout=0.05, **options):
    registry = ToolRegistry()
    registry.register(tool)
    return AgentHarness(
        model=MockModel([dict(step) for step in script]), registry=registry,
        policy=PermissionPolicy.allow("send_email", reason="test"),
        context=ContextManager(system_prompt="test"),
        event_log=EventLog(clock=TickClock()), tool_timeout=tool_timeout, **options,
    )


def wait_for(delivered, count: int) -> None:
    limit = time.monotonic() + HANG * 3
    while len(delivered) < count and time.monotonic() < limit:
        time.sleep(0.01)


def test_a_hanging_side_effect_is_abandoned_refused_and_remembers_its_outcome():
    tool, delivered = mailbox()
    harness = agent([SEND, SEND, {"text": "sent"}], tool)
    result = harness.run("send one email")

    first, repeat = result.tool_calls
    assert first.extra == {"unknown_outcome": True}
    assert "resolve_pending_operation()" in first.rendered
    assert result.unknown_outcomes == 1
    assert result.tool_failures == 2  # the abandoned call and the refused repeat
    error = harness.events.events("tool_error")[0].data
    assert error["outcome_unknown"] is True and error["attempts"] == 1

    # The model asks for the same email again. Nobody knows yet whether the
    # first attempt landed, so the repeat is refused.
    assert repeat.extra == {"refused": True}
    assert delivered == []  # the abandoned worker is still running...

    wait_for(delivered, 1)
    assert delivered == ["a@example.com"]  # ...and its effect lands anyway

    # The recovery state comes from the log: the call stays refused until settled.
    recovery = RunRecovery.from_events(harness.events.events())
    assert recovery.guard("send_email", ARGUMENTS, idempotent=False) == "unknown_outcome"
    assert harness.resolve_pending_operation(completed=True, name="send_email",
                                             arguments=ARGUMENTS) is True
    # Once the operator confirms the effect, the same call is a duplicate.
    settled = RunRecovery.from_events(harness.events.events())
    assert settled.guard("send_email", ARGUMENTS, idempotent=False) == "duplicate"


def test_an_unsettled_call_is_still_refused_after_a_checkpoint(tmp_path):
    tool, delivered = mailbox()
    first = agent([SEND, SEND, {"text": "sent"}], tool)
    first.run("send one email")
    manager = CheckpointManager(tmp_path / "cps")
    checkpoint = first.checkpoint(manager)
    assert checkpoint.refused_operations == [operation_signature("send_email", ARGUMENTS)]

    second = agent([SEND, {"text": "sent"}], mailbox()[0])
    result = second.resume(manager.load(checkpoint.checkpoint_id))
    first_this_session = [c for c in result.tool_calls if not c.extra.get("prior_session")][0]
    assert first_this_session.extra == {"refused": True}


class Operator:
    """Plays the operator: settles the hanging call before the model's third reply."""

    name = "mock-model-v1"

    def __init__(self, script, harness, completed: bool) -> None:
        self.inner = MockModel([dict(step) for step in script])
        self.harness = harness
        self.completed = completed

    def complete(self, messages, tools=None):
        if self.inner.cursor == 2:
            self.harness.resolve_pending_operation(completed=self.completed, name="send_email",
                                                   arguments=ARGUMENTS)
        return self.inner.complete(messages, tools)


@pytest.mark.parametrize("completed, suppressed, deliveries", [(True, True, 1), (False, False, 2)])
def test_a_settled_call_is_skipped_or_repeated(tmp_path, completed, suppressed, deliveries):
    tool, delivered = mailbox()
    harness = agent([], tool)
    harness.model = Operator([SEND, SEND, SEND, {"text": "sent"}], harness, completed)
    result = harness.run("send one email")

    refused, third = result.tool_calls[1:]
    assert refused.extra == {"refused": True}
    assert third.extra == ({"suppressed": True} if suppressed else {})
    assert result.suppressed_duplicates == int(suppressed)
    wait_for(delivered, deliveries)
    # With completed=True the operator confirmed the effect, so nothing new
    # ran. With completed=False the call was repeated: two emails exist,
    # because the abandoned first attempt landed after all.
    assert len(delivered) == deliveries


def test_an_idempotent_tool_that_hangs_is_simply_retried():
    calls = []

    def slow_once() -> str:
        calls.append(1)
        time.sleep(0.2 if len(calls) == 1 else 0)
        return "notes"

    tool = Tool("read_notes", "reads the notes", {}, slow_once)
    harness = agent([{"tool_calls": [{"name": "read_notes", "arguments": {}}]}, {"text": "done"}],
                    tool)
    harness.policy = PermissionPolicy.allow("read_notes", reason="test")
    result = harness.run("read the notes")
    assert result.tool_calls[0].ok and result.tool_calls[0].rendered == "notes"
    assert result.unknown_outcomes == 0 and calls == [1, 1]


def test_without_a_call_timeout_the_loop_waits_for_the_call():
    tool, delivered = mailbox(hang=0.1)
    harness = agent([SEND, {"text": "sent"}], tool, tool_timeout=None,
                    retry=RetryController(call_timeout=None))
    result = harness.run("send one email")
    assert result.tool_calls[0].ok and result.unknown_outcomes == 0
    assert delivered == ["a@example.com"]
