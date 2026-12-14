"""Tests for state, memory and checkpoints."""

import json

import pytest

from harness.checkpoints import Checkpoint, CheckpointManager, validate_checkpoint_id
from harness.events import EventLog, TickClock
from harness.state import PersistentMemory, SessionState, derive_state


def test_session_state_counters():
    state = SessionState(task_id="t1")
    assert state.touch("turn") == 1
    assert state.touch("turn") == 2
    assert state.counters == {"turn": 2}


def test_persistent_memory_roundtrip(tmp_path):
    memory = PersistentMemory(tmp_path / "mem.json")
    memory.set("preferred_style", "concise")
    reloaded = PersistentMemory(tmp_path / "mem.json")
    assert reloaded.get("preferred_style") == "concise"
    assert reloaded.keys() == ["preferred_style"]


def test_persistent_memory_delete_and_save(tmp_path):
    memory = PersistentMemory(tmp_path / "mem.json")
    memory.set("a", 1)
    memory.set("b", 2)
    memory.delete("a")
    assert PersistentMemory(tmp_path / "mem.json").as_dict() == {"b": 2}


def _sample_log() -> EventLog:
    log = EventLog(clock=TickClock())
    log.append("task_start", task_id="t")
    log.append("turn_start", turn=1)
    log.append("model_call", prompt_tokens=5)
    written = log.append("tool_call", name="write_file", arguments={"path": "a.txt"})
    log.append("tool_result", name="write_file", ok=True, call_seq=written.seq)
    log.append("turn_start", turn=2)
    log.append("model_call", prompt_tokens=6)
    denied = log.append("tool_call", name="delete_file", arguments={})
    log.append("permission_denied", tool="delete_file", reason="no rule allows it",
               call_seq=denied.seq)
    failed = log.append("tool_call", name="bad_tool", arguments={})
    log.append("tool_error", name="bad_tool", error="boom", attempts=1, call_seq=failed.seq)
    log.append("final_answer", answer="done")
    return log


def test_derive_state_rebuilds_summary():
    state = derive_state(_sample_log())
    assert state["turns"] == 2
    assert state["model_calls"] == 2
    assert [call["name"] for call in state["tool_calls"]] == ["write_file", "delete_file", "bad_tool"]
    assert state["tool_calls"][0] == {"name": "write_file", "ok": True, "outcome": "tool_result"}
    assert state["tool_calls"][1]["ok"] is False
    assert state["denied"] == ["delete_file"]
    assert state["final_answer"] == "done"


def test_derive_state_collects_errors():
    state = derive_state(_sample_log())
    assert state["errors"] == ["boom"]


def test_derive_state_pairs_interleaved_calls_by_their_sequence_number():
    log = EventLog(clock=TickClock())
    first = log.append("tool_call", name="read_file")
    second = log.append("tool_call", name="write_file")
    log.append("tool_result", name="read_file", ok=True, call_seq=first.seq)
    log.append("tool_error", name="write_file", error="disk full", call_seq=second.seq)
    assert [(call["name"], call["ok"], call["outcome"]) for call in derive_state(log)["tool_calls"]] == [
        ("read_file", True, "tool_result"), ("write_file", False, "tool_error")]


def test_derive_state_reports_an_open_call_and_an_unknown_outcome():
    log = EventLog(clock=TickClock())
    timed_out = log.append("tool_call", name="send_email")
    log.append("tool_error", name="send_email", error="timed out", attempts=1,
               outcome_unknown=True, signature="sig", call_seq=timed_out.seq)
    log.append("tool_call", name="write_file")  # the run stopped while it was in flight
    calls = derive_state(log)["tool_calls"]
    assert calls[0] == {"name": "send_email", "ok": False, "outcome": "tool_error",
                        "outcome_unknown": True}
    assert calls[1] == {"name": "write_file", "ok": None, "outcome": "open"}


def test_derive_state_counts_a_suppressed_repeat_as_already_done():
    log = EventLog(clock=TickClock())
    call = log.append("tool_call", name="send_email")
    log.append("duplicate_suppressed", name="send_email", call_seq=call.seq)
    assert derive_state(log)["tool_calls"] == [
        {"name": "send_email", "ok": True, "outcome": "duplicate_suppressed"}]


def test_a_failed_memory_save_keeps_the_previous_file(tmp_path, monkeypatch):
    import os

    path = tmp_path / "mem.json"
    memory = PersistentMemory(path)
    memory.set("a", 1)

    def interrupted(*args):
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", interrupted)
    with pytest.raises(OSError, match="disk full"):
        memory.set("a", 2)
    assert json.loads(path.read_text(encoding="utf-8")) == {"a": 1}
    assert [entry.name for entry in tmp_path.iterdir()] == ["mem.json"]  # no temporary file left


def test_checkpoint_save_and_load(tmp_path):
    manager = CheckpointManager(tmp_path / "cps")
    checkpoint = Checkpoint(
        checkpoint_id="task-001",
        task_id="t-001",
        created_at=1000.0,
        context_messages=[{"role": "user", "content": "hi"}],
        system_prompt="sys",
        scratch="",
        pending_steps=["step2"],
        note="crash after step1",
    )
    manager.save(checkpoint)
    loaded = manager.load("task-001")
    assert loaded.pending_steps == ["step2"]
    assert loaded.context_messages == [{"role": "user", "content": "hi"}]


def test_checkpoint_latest_and_listing(tmp_path):
    manager = CheckpointManager(tmp_path / "cps")
    for index, created in enumerate([100.0, 300.0, 200.0]):
        manager.save(Checkpoint(checkpoint_id=f"cp-{index}", task_id="t",
                                created_at=created, note=""))
    assert manager.latest().checkpoint_id == "cp-1"  # created_at=300


def test_checkpoint_capture_snapshots_context(tmp_path):
    from harness.context import ContextManager

    context = ContextManager(system_prompt="sys")
    context.add_user("task")
    context.set_scratch("note")
    session = SessionState(task_id="t9", pending_steps=["s2"])
    manager = CheckpointManager(tmp_path / "cps")
    checkpoint = manager.capture(task_id="t9", sequence=1, context=context,
                                 session=session, note="interrupted mid-plan")
    assert checkpoint.checkpoint_id == "t9-cp001"
    assert checkpoint.system_prompt == "sys"
    assert checkpoint.pending_steps == ["s2"]
    manager.save(checkpoint)
    assert manager.load("t9-cp001").note == "interrupted mid-plan"


# -- durable recovery -------------------------------------------------------------------

def _recovery_checkpoint(**overrides) -> Checkpoint:
    fields = dict(
        checkpoint_id="task-cp001", task_id="task", created_at=5.0,
        spec={"task_id": "task", "prompt": "write a.txt",
              "criteria": [{"kind": "file_exists", "params": {"path": "a.txt"}}]},
        turns_completed=2, event_offset=14,
        pending_operation={"name": "write_file", "arguments": {"path": "a.txt"},
                           "idempotent": True},
        prior_tool_calls=[{"name": "read_file", "ok": True}],
        completed_operations=[{"name": "send_email", "signature": "sig-1"}],
        refused_operations=["sig-2"],
        prior_ledger={"total_tokens": 120}, workspace_root="/tmp/ws",
    )
    fields.update(overrides)
    return Checkpoint(**fields)


def test_checkpoint_round_trip_keeps_recovery_fields(tmp_path):
    manager = CheckpointManager(tmp_path / "cps")
    manager.save(_recovery_checkpoint(note="crashed mid-write"))
    loaded = manager.load("task-cp001")
    assert loaded.spec["criteria"][0]["kind"] == "file_exists"
    assert loaded.turns_completed == 2
    assert loaded.event_offset == 14
    assert loaded.pending_operation["name"] == "write_file"
    assert loaded.prior_tool_calls == [{"name": "read_file", "ok": True}]
    assert loaded.completed_operations == [{"name": "send_email", "signature": "sig-1"}]
    assert loaded.refused_operations == ["sig-2"]
    assert loaded.prior_ledger == {"total_tokens": 120}
    assert loaded.workspace_root == "/tmp/ws"
    assert loaded.note == "crashed mid-write"


def test_checkpoint_written_before_recovery_fields_still_loads(tmp_path):
    path = tmp_path / "legacy.json"
    path.write_text(json.dumps({
        "checkpoint_id": "legacy", "task_id": "t", "created_at": 1.0,
        "context_messages": [{"role": "user", "content": "hi"}],
    }), encoding="utf-8")
    loaded = CheckpointManager(tmp_path).load("legacy")
    assert loaded.spec is None
    assert loaded.turns_completed == 0
    assert loaded.event_offset == 0
    assert loaded.pending_operation is None
    assert loaded.prior_tool_calls == []


@pytest.mark.parametrize("bad_id", ["../escaped", "../../etc/passwd", "a/b", "", ".hidden", "a b", "x" * 101])
def test_checkpoint_ids_cannot_escape_the_directory(tmp_path, bad_id):
    with pytest.raises(ValueError, match="invalid checkpoint id"):
        validate_checkpoint_id(bad_id)
    with pytest.raises(ValueError):
        _recovery_checkpoint(checkpoint_id=bad_id)
    manager = CheckpointManager(tmp_path / "cps")
    with pytest.raises(ValueError):
        manager.load(bad_id)


def test_traversal_checkpoint_never_leaves_the_directory(tmp_path):
    manager = CheckpointManager(tmp_path / "cps")
    manager.save(_recovery_checkpoint())
    assert sorted(p.name for p in tmp_path.rglob("*.json")) == ["task-cp001.json"]


def test_make_id_sanitizes_task_ids():
    assert CheckpointManager.make_id("../escape/attempt", 7) == "escape_attempt-cp007"
    assert CheckpointManager.make_id("task", 1) == "task-cp001"
    assert CheckpointManager.make_id("...", 1) == "task-cp001"


def test_unknown_checkpoint_fields_are_reported(tmp_path):
    path = tmp_path / "newer.json"
    path.write_text(json.dumps({
        "checkpoint_id": "newer", "task_id": "t", "created_at": 1.0, "teleport": True,
    }), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown fields \\['teleport'\\]"):
        CheckpointManager(tmp_path).load("newer")


def test_save_is_atomic_and_leaves_no_partial_file(tmp_path):
    manager = CheckpointManager(tmp_path / "cps")
    manager.save(_recovery_checkpoint())
    manager.save(_recovery_checkpoint(turns_completed=3))
    names = sorted(p.name for p in (tmp_path / "cps").iterdir())
    assert names == ["task-cp001.json"]
    assert manager.load("task-cp001").turns_completed == 3


def test_capture_carries_recovery_fields(tmp_path):
    from harness.context import ContextManager

    context = ContextManager(system_prompt="sys")
    context.add_user("task")
    checkpoint = CheckpointManager(tmp_path / "cps").capture(
        task_id="t9", sequence=2, context=context, session=SessionState(task_id="t9"),
        spec={"task_id": "t9", "prompt": "task"}, turns_completed=1, event_offset=9,
        pending_operation={"name": "write_file"}, prior_tool_calls=[{"name": "list_files", "ok": True}],
    )
    assert checkpoint.checkpoint_id == "t9-cp002"
    assert checkpoint.event_offset == 9 and checkpoint.turns_completed == 1
    assert checkpoint.pending_operation == {"name": "write_file"}
