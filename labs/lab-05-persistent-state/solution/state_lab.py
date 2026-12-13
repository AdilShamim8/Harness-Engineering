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
from harness.permissions import AutoApprove, PermissionPolicy, Rule  # noqa: E402
from harness.providers import MockModel  # noqa: E402
from harness.sandbox import WorkspaceSandbox, workspace_tools  # noqa: E402
from harness.spec import TaskSpec, file_exists  # noqa: E402
from harness.state import PersistentMemory, SessionState  # noqa: E402
from harness.tools import ToolRegistry  # noqa: E402


def build(script, workspace_root=None):
    sandbox = WorkspaceSandbox(root=workspace_root)
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    return AgentHarness(
        model=MockModel([dict(step) for step in script]),
        registry=registry,
        policy=PermissionPolicy([Rule("*_file", "allow", ""), Rule("list_files", "allow", "")]),
        approvals=AutoApprove(),
        context=ContextManager(system_prompt="recovery lab"),
        sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
    )


def run_with_recovery(harness: AgentHarness, spec: TaskSpec, manager: CheckpointManager,
                      interrupt_after: int) -> dict:
    """Run until interrupted; capture and save a checkpoint; report."""
    result = harness.run(spec, interrupt_after=interrupt_after)
    checkpoint = manager.capture(
        task_id=spec.task_id, sequence=1, context=harness.context,
        session=SessionState(task_id=spec.task_id, pending_steps=["remaining work"]),
        note="interrupted mid-task",
    )
    manager.save(checkpoint)
    return {
        "status": result.status,
        "files_so_far": sorted(result.files),
        "checkpoint_id": checkpoint.checkpoint_id,
        "context_messages_saved": len(checkpoint.context_messages),
    }


def resume_from(manager: CheckpointManager, harness_factory) -> dict:
    """Fresh harness (empty context) resumes from the latest checkpoint."""
    checkpoint = manager.latest()
    if checkpoint is None:
        return {"status": "no checkpoint"}
    harness = harness_factory()
    result = harness.resume(checkpoint)
    return {
        "status": result.status,
        "files": sorted(result.files),
        "final_answer": result.final_answer,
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
