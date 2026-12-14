"""Lab 05 reference solution: persistent state, checkpoints, recovery."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from harness.agent import AgentHarness  # noqa: E402
from harness.checkpoints import CheckpointManager  # noqa: E402
from harness.context import ContextManager  # noqa: E402
from harness.events import EventLog, TickClock  # noqa: E402
from harness.permissions import PermissionPolicy  # noqa: E402
from harness.providers import MockModel  # noqa: E402
from harness.sandbox import WorkspaceSandbox, workspace_tools  # noqa: E402
from harness.spec import TaskSpec  # noqa: E402
from harness.state import PersistentMemory  # noqa: E402
from harness.tools import ToolRegistry  # noqa: E402


def build(script, workspace_root=None):
    """A harness that can read, list and write files in one workspace.

    ``delete_file`` is registered but not on the allowlist: a policy with no
    rule for a tool denies it (deny by default, Module 08).
    """
    sandbox = WorkspaceSandbox(root=workspace_root)
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    return AgentHarness(
        model=MockModel([dict(step) for step in script]),
        registry=registry,
        policy=PermissionPolicy.allow("read_file", "write_file", "list_files",
                                      reason="lab 05: workspace files only"),
        context=ContextManager(system_prompt="recovery lab"),
        sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
    )


def run_with_recovery(harness: AgentHarness, spec: TaskSpec, manager: CheckpointManager,
                      interrupt_after: int) -> dict:
    """Run until interrupted; checkpoint; report what survives the crash.

    One ``harness.checkpoint()`` call captures the context *and* what a resumed
    run needs to stay the same run: the task with its acceptance criteria, the
    turns already used and the record of which calls already completed.
    """
    result = harness.run(spec, interrupt_after=interrupt_after)
    checkpoint = harness.checkpoint(manager, note="interrupted mid-task")
    return {
        "status": result.status,
        "outcome": result.outcome,
        "files_so_far": sorted(result.files),
        "checkpoint_id": checkpoint.checkpoint_id,
        "context_messages_saved": len(checkpoint.context_messages),
        "turns_completed": checkpoint.turns_completed,
        "criteria_saved": len(checkpoint.spec["criteria"]),
        "workspace_root": checkpoint.workspace_root,
    }


def resume_from(manager: CheckpointManager, harness_factory) -> dict:
    """A fresh harness (empty context, the same workspace) resumes the latest checkpoint.

    The checkpoint records *where* the files live; it does not contain them.
    The new harness must be pointed at that workspace, otherwise the resumed
    run is verified against an empty directory and fails.
    """
    checkpoint = manager.latest()
    if checkpoint is None:
        return {"status": "no checkpoint"}
    harness = harness_factory(checkpoint.workspace_root)
    result = harness.resume(checkpoint)
    return {
        "status": result.status,
        "outcome": result.outcome,
        "files": sorted(result.files),
        "final_answer": result.final_answer,
        "resumed_from": result.resumed_from["checkpoint_id"],
        "verified": result.verification.passed if result.verification else None,
    }


class MemoryBook:
    """Persistent kv memory across sessions, backed by MiniHarness."""

    def __init__(self, path) -> None:
        self.memory = PersistentMemory(path)

    def remember(self, key: str, value) -> None:
        self.memory.set(key, value)

    def recall(self, key: str, default=None):
        return self.memory.get(key, default)

    def keys(self) -> list[str]:
        return self.memory.keys()


def audit(inventory, event_log) -> dict:
    """Cross-check inventory 'passed' items against event-log evidence."""
    tool_results = {event.data.get("name") for event in event_log.events("tool_result")}
    problems = []
    for item_id, item in inventory.items.items():
        if item.status == "passed" and "write_file" not in tool_results:
            problems.append({"item": item_id, "flag": "UNVERIFIED",
                             "reason": "no write evidence in event log"})
    return {"problems": problems}
