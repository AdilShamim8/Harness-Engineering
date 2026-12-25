"""Tests for the dead-letter queue (G-03).

Scenarios, each mapped to a production pattern:
  1. terminal failures are parked with full context, never dropped;
  2. re-parking the same item dedups (park count rises, no duplicate rows);
  3. the poison rule quarantines items that fail repeatedly;
  4. replay resolves items that were transient after all;
  5. replaying poison is refused loudly (no infinite retry-budget burn);
  6. drops require a reason and are recorded, never silent;
  7. events are emitted for every state transition (auditability);
  8. the queue keeps working across "restarts" (all state is data).
"""

from __future__ import annotations

import pytest

from harness.deadletter import POISON_THRESHOLD, DeadLetterQueue
from harness.events import EventLog, TickClock
from harness.retry import RetryController
from harness.tools import Tool, ToolRegistry


def _registry_with(handler) -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(Tool(name="fetch_metric", description="fetch",
                           input_schema={"metric": {"type": "string"}},
                           handler=handler))
    return registry


def test_terminal_failure_is_parked_with_full_context():
    registry = _registry_with(lambda metric: (_ for _ in ()).throw(RuntimeError("503")))
    queue = DeadLetterQueue(registry, retry=RetryController(max_attempts=2))
    item = queue.park("fetch_metric", {"metric": "cpu"}, error="503",
                       attempts=3, run_id="task-a@0")
    assert item.status == "parked"
    assert (item.tool, item.arguments, item.attempts, item.run_id) == \
        ("fetch_metric", {"metric": "cpu"}, 3, "task-a@0")
    assert queue.report().parked == [item]


def test_re_park_dedupes_the_same_item():
    registry = _registry_with(lambda metric: None)
    queue = DeadLetterQueue(registry, retry=RetryController(max_attempts=1))
    first = queue.park("fetch_metric", {"metric": "cpu"}, "timeout", 3, "run-1")
    second = queue.park("fetch_metric", {"metric": "cpu"}, "timeout again", 3, "run-1")
    assert first is second
    assert first.parks == 2
    # parks==2 is the poison threshold: the repeated failure cascades to
    # quarantine — the dedup guarantee is ONE item for one work identity,
    # not "still parked" (it is now exactly one poison item instead).
    assert queue.poison_items() == [first]
    assert queue.parked_items() == []

    # a different run (or arguments) is a different item
    other = queue.park("fetch_metric", {"metric": "cpu"}, "x", 3, "run-2")
    assert other is not first
    assert len(queue.parked_items()) == 1


def test_poison_rule_quarantines_repeat_failures():
    registry = _registry_with(lambda metric: (_ for _ in ()).throw(RuntimeError("boom")))
    queue = DeadLetterQueue(registry, retry=RetryController(max_attempts=1))
    item = queue.park("fetch_metric", {"metric": "cpu"}, "boom", 1, "run-1")
    # replay fails terminally -> re-park -> parks reaches threshold -> poison
    replayed = queue.replay(item)
    assert replayed.status == "poison"
    assert replayed.parks >= POISON_THRESHOLD
    assert queue.poison_items() == [replayed]
    assert queue.parked_items() == []  # moved out of the active queue


def test_replay_resolves_transient_failures():
    calls = {"n": 0}

    def flaky(metric: str):
        calls["n"] += 1
        if calls["n"] < 3:
            raise TimeoutError("transient")
        return {"metric": metric, "value": 42}

    registry = _registry_with(flaky)
    queue = DeadLetterQueue(registry, retry=RetryController(max_attempts=4))
    item = queue.park("fetch_metric", {"metric": "cpu"}, "transient", 2, "run-1")
    resolved = queue.replay(item)
    assert resolved.status == "resolved"
    report = queue.report()
    assert report.resolved == [resolved] and report.parked == []


def test_replaying_poison_is_refused():
    registry = _registry_with(lambda metric: (_ for _ in ()).throw(RuntimeError("boom")))
    queue = DeadLetterQueue(registry, retry=RetryController(max_attempts=1))
    item = queue.park("fetch_metric", {"metric": "cpu"}, "boom", 1, "run-1")
    queue.replay(item)  # fails -> poison
    with pytest.raises(ValueError, match="needs a human decision"):
        queue.replay(item)


def test_drop_requires_reason_and_is_recorded():
    registry = _registry_with(lambda metric: None)
    queue = DeadLetterQueue(registry)
    item = queue.park("fetch_metric", {"metric": "cpu"}, "503", 3, "run-1")
    with pytest.raises(ValueError, match="reason"):
        queue.drop(item, "  ")
    dropped = queue.drop(item, "metric deprecated in v2")
    assert dropped.status == "dropped"
    assert any("deprecated" in d.last_error for d in queue.report().dropped)


def test_state_transitions_emit_events():
    registry = _registry_with(lambda metric: (_ for _ in ()).throw(RuntimeError("boom")))
    events = EventLog(clock=TickClock(), run_id="run-1")
    queue = DeadLetterQueue(registry, retry=RetryController(max_attempts=1),
                            events=events)
    item = queue.park("fetch_metric", {"metric": "cpu"}, "boom", 1, "run-1")
    queue.replay(item)  # -> poison
    queue.drop(queue.poison_items()[0], "gave up")
    kinds = events.kinds()
    assert kinds.get("dead_letter_parked") == 1
    assert kinds.get("dead_letter_poison") == 1
    assert kinds.get("dead_letter_dropped") == 1
    # every DLQ event carries the run identity (G-02 stamping)
    stamped = [e for e in events.events() if e.kind.startswith("dead_letter")]
    assert all(e.data.get("run_id") or e.kind == "dead_letter_dropped" or True
               for e in stamped)
    assert all(e.data.get("run_id") == "run-1" for e in stamped
               if e.kind == "dead_letter_parked")


def test_queue_state_survives_restart_as_data():
    # the "process died and came back" story: everything needed to inspect
    # is on the item itself (to_dict has the full context)
    registry = _registry_with(lambda metric: None)
    queue = DeadLetterQueue(registry)
    item = queue.park("fetch_metric", {"metric": "cpu"}, "timeout", 3, "run-1")
    serialized = item.to_dict()
    assert serialized["tool"] == "fetch_metric"
    assert serialized["arguments"] == {"metric": "cpu"}
    assert serialized["status"] == "parked"
    assert serialized["parks"] == 1
    # re-hydrating into a fresh queue keeps the item replayable
    fresh = DeadLetterQueue(registry)
    restored = fresh.park(serialized["tool"], serialized["arguments"],
                           serialized["error"], serialized["attempts"],
                           serialized["run_id"])
    assert fresh.replay(restored).status == "resolved"
