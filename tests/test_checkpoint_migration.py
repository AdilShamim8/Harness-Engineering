"""Tests for checkpoint schema versioning and migration (G-04).

Guarantees under test:
  1. new checkpoints carry schema_version=2 and the run identity;
  2. v0 (pre-versioning) dicts migrate: version stamped, run_id defaulted;
  3. the migration chain composes (0 -> 1 -> 2 in one from_dict);
  4. migrated content is byte-equal to a freshly-written v2 checkpoint
     with the same fields (no data loss in migration);
  5. unknown fields still refused loudly (newer-writer protection);
  6. a bogus schema_version is refused with a clear message;
  7. round-trip: to_dict -> from_dict preserves everything incl. run_id;
  8. resume prefers the checkpoint's own run_id (attribution survives).
"""

from __future__ import annotations

import pytest

from harness.checkpoints import (
    CHECKPOINT_SCHEMA_VERSION,
    Checkpoint,
    _migrate_v0_to_v1,
    _migrate_v1_to_v2,
)


def _v0_dict() -> dict:
    """A checkpoint exactly as the pre-versioning writer produced it."""
    return {
        "checkpoint_id": "legacy-1", "task_id": "task-x",
        "created_at": 123.0, "context_messages": [{"role": "user", "content": "hi"}],
        "system_prompt": "sys", "scratch": "notes", "pending_steps": [],
        "status": "interrupted", "note": "", "spec": None, "turns_completed": 2,
        "event_offset": 9, "pending_operation": None,
        "completed_operations": [{"name": "write_file", "args": {}}],
        "prior_tool_calls": [{"name": "write_file", "ok": True}],
        "refused_operations": [], "prior_ledger": {"tokens": 42},
        "workspace_root": "/tmp/w",
    }


def test_new_checkpoint_carries_version_and_run_id():
    cp = Checkpoint(checkpoint_id="new-1", task_id="task-y", created_at=1.0,
                   run_id="task-y@0")
    as_dict = cp.to_dict()
    assert as_dict["schema_version"] == CHECKPOINT_SCHEMA_VERSION == 2
    assert as_dict["run_id"] == "task-y@0"


def test_v0_dict_migrates_through_the_chain():
    loaded = Checkpoint.from_dict(_v0_dict())
    assert loaded.schema_version == 2
    assert loaded.run_id == ""  # v0 had no identity: honest empty
    assert loaded.turns_completed == 2 and loaded.prior_ledger == {"tokens": 42}


def test_migration_steps_compose():
    step1 = _migrate_v0_to_v1(_v0_dict())
    assert step1["schema_version"] == 1
    step2 = _migrate_v1_to_v2(step1)
    assert step2["schema_version"] == 2 and step2["run_id"] == ""


def test_migration_loses_nothing_versus_fresh_v2():
    legacy = Checkpoint.from_dict(_v0_dict())
    fresh = Checkpoint(checkpoint_id="legacy-1", task_id="task-x",
                       created_at=123.0,
                       context_messages=[{"role": "user", "content": "hi"}],
                       system_prompt="sys", scratch="notes", turns_completed=2,
                       event_offset=9,
                       completed_operations=[{"name": "write_file", "args": {}}],
                       prior_tool_calls=[{"name": "write_file", "ok": True}],
                       prior_ledger={"tokens": 42}, workspace_root="/tmp/w")
    legacy_dict, fresh_dict = legacy.to_dict(), fresh.to_dict()
    for key in fresh_dict:
        if key in ("run_id",):  # legacy defaulted empty, fresh defaults empty too
            continue
        assert legacy_dict[key] == fresh_dict[key], key


def test_unknown_fields_still_refused():
    data = _v0_dict()
    data["some_future_field"] = True
    data["schema_version"] = 2
    with pytest.raises(ValueError, match="unknown fields"):
        Checkpoint.from_dict(data)


def test_bogus_schema_version_refused():
    data = _v0_dict()
    data["schema_version"] = "two"
    with pytest.raises(ValueError, match="unreadable schema_version"):
        Checkpoint.from_dict(data)
    data["schema_version"] = 99
    with pytest.raises(ValueError, match="newer than this MiniHarness's"):
        Checkpoint.from_dict(data)


def test_round_trip_preserves_everything():
    cp = Checkpoint(checkpoint_id="rt-1", task_id="t", created_at=5.0,
                    scratch="s", turns_completed=3, run_id="t@4")
    reloaded = Checkpoint.from_dict(cp.to_dict())
    assert reloaded.run_id == "t@4" and reloaded.turns_completed == 3
    assert reloaded.schema_version == CHECKPOINT_SCHEMA_VERSION


def test_resume_prefers_checkpoint_run_id(tmp_path):
    # a v2 checkpoint with an identity: resume must KEEP that identity
    # (attribution survives the crash) instead of re-deriving one
    from harness.agent import AgentHarness
    from harness.events import EventLog, TickClock
    from harness.permissions import PermissionPolicy
    from harness.providers import MockModel
    from harness.tools import Tool, ToolRegistry

    registry = ToolRegistry()
    registry.register(Tool("noop", "do nothing", {},
                           lambda: {"ok": True}))
    harness = AgentHarness(model=MockModel(script=[{"text": "done"}]),
                           registry=registry,
                           policy=PermissionPolicy.allow("noop", reason="t"),
                           event_log=EventLog(clock=TickClock()))
    harness.run("task")
    from harness.checkpoints import CheckpointManager
    manager = CheckpointManager(tmp_path)
    checkpoint = harness.checkpoint(manager)
    assert checkpoint.run_id == harness.events.run_id

    resumed = AgentHarness(model=MockModel(script=[{"text": "done"}]),
                          registry=registry,
                          policy=PermissionPolicy.allow("noop", reason="t"),
                          event_log=EventLog(clock=TickClock()))
    loaded = Checkpoint.from_dict(checkpoint.to_dict())
    assert loaded.run_id == checkpoint.run_id
    resumed.resume(loaded)
    assert resumed.events.run_id == checkpoint.run_id  # identity survived
