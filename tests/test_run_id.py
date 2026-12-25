"""Tests for run_id attribution on event logs (G-02).

The guarantees under test:
  1. a fresh log adopts a deterministic run id and stamps every event;
  2. a resumed run keeps the identity of the original run;
  3. a loaded (from_jsonl) log restores the id and stamps appends with it;
  4. a log containing two ids is detectable via run_ids();
  5. setting run_id mid-log is refused loudly;
  6. determinism is preserved: identical runs produce identical jsonl.
"""

from __future__ import annotations

import pytest

from harness.agent import AgentHarness
from harness.events import EventLog, TickClock
from harness.permissions import PermissionPolicy
from harness.providers import MockModel
from harness.spec import TaskSpec, file_exists
from harness.tools import Tool, ToolRegistry


def _harness(script: list[dict]) -> AgentHarness:
    registry = ToolRegistry()
    registry.register(Tool("write_file", "write", {"path": {"type": "string"}},
                           lambda path: {"written": path}))
    return AgentHarness(
        model=MockModel(script=script),
        registry=registry,
        policy=PermissionPolicy.allow("write_file", reason="t"),
        event_log=EventLog(clock=TickClock()),
    )


def test_fresh_run_stamps_every_event_with_run_id():
    harness = _harness([{"tool_calls": [{"name": "write_file",
                                         "arguments": {"path": "a.txt"}}]},
                        {"text": "done"}])
    harness.run(TaskSpec(task_id="task-a", prompt="write"))
    assert harness.events.run_id == "task-a@0"
    stamped = [event for event in harness.events.events()
               if event.data.get("run_id") == "task-a@0"]
    assert stamped and len(stamped) == len(harness.events.events())


def test_run_id_is_deterministic_not_random():
    identifiers = set()
    for _ in range(3):
        harness = _harness([{"text": "done"}])
        harness.run("hello")
        identifiers.add(harness.events.run_id)
    assert identifiers == {"adhoc@0"}


def test_resumed_run_keeps_the_original_identity():
    import tempfile
    from pathlib import Path

    from harness.checkpoints import CheckpointManager
    harness = _harness([
        {"tool_calls": [{"name": "write_file", "arguments": {"path": "a.txt"}}]},
        {"text": "done"},
    ])
    spec = TaskSpec(task_id="task-r", prompt="write", criteria=[file_exists("a.txt")])
    harness.run(spec, interrupt_after=1)
    manager = CheckpointManager(Path(tempfile.mkdtemp()))
    checkpoint = harness.checkpoint(manager)

    resumed = _harness([{"text": "done"}])
    resumed.resume(manager.load(checkpoint.checkpoint_id))
    # the resumed run IS the same run: same identity, and every event in
    # the resumed harness's log carries it
    assert resumed.events.run_id == "task-r@0"
    assert all(event.data.get("run_id") == "task-r@0"
               for event in resumed.events.events())


def test_loaded_log_restores_id_and_stamps_appends():
    log = EventLog(clock=TickClock())
    log.set_run_id("task-x@0")
    log.append("task_start", task_id="task-x")
    loaded = EventLog.from_jsonl(log.to_jsonl())
    assert loaded.run_id == "task-x@0"
    loaded.append("task_end", status="completed")
    assert loaded.events("task_end")[0].data["run_id"] == "task-x@0"


def test_run_ids_detects_log_mixing():
    first = EventLog(clock=TickClock(), run_id="run-1")
    first.append("task_start")
    second = EventLog(clock=TickClock(), run_id="run-2")
    second.append("task_start")
    mixed = EventLog.from_jsonl(first.to_jsonl() + second.to_jsonl())
    assert mixed.run_ids() == ["run-1", "run-2"]


def test_setting_run_id_mid_log_is_refused():
    log = EventLog(clock=TickClock())
    log.append("task_start")
    with pytest.raises(RuntimeError, match="before the first event"):
        log.set_run_id("late-id")


def test_unset_run_id_leaves_log_shape_unchanged():
    # backward compatibility: a log that never sets run_id is byte-identical
    # to the pre-G-02 format
    log = EventLog(clock=TickClock())
    log.append("task_start", task_id="t")
    line = log.to_jsonl().strip()
    assert "run_id" not in line


def test_explicit_run_id_roundtrips_through_jsonl():
    log = EventLog(clock=TickClock(), run_id="ops-42")
    log.append("task_start", task_id="t")
    reloaded = EventLog.from_jsonl(log.to_jsonl())
    assert reloaded.run_id == "ops-42"
    assert reloaded.run_ids() == ["ops-42"]
