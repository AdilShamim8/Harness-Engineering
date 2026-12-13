"""Tests for state, memory and checkpoints."""


from harness.checkpoints import Checkpoint, CheckpointManager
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
    log.append("tool_call", name="write_file", ok=True)
    log.append("tool_result", name="write_file", ok=True)
    log.append("turn_start", turn=2)
    log.append("model_call", prompt_tokens=6)
    log.append("permission_denied", tool="delete_file")
    log.append("tool_error", name="bad_tool", error="boom")
    log.append("final_answer", answer="done")
    return log


def test_derive_state_rebuilds_summary():
    state = derive_state(_sample_log())
    assert state["turns"] == 2
    assert state["model_calls"] == 2
    assert state["tool_calls"] == [{"name": "write_file", "ok": True}]
    assert state["denied"] == ["delete_file"]
    assert state["final_answer"] == "done"


def test_derive_state_collects_errors():
    state = derive_state(_sample_log())
    assert state["errors"] == ["boom"]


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
