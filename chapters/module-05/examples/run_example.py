#!/usr/bin/env python3
"""Module 05 example: crash, checkpoint, resume — end to end.

Session 1: an agent writes feature A, then is interrupted (cooperative).
A checkpoint captures context + pending steps; the inventory records
that A is done and B is next.
Session 2: a FRESH harness (empty context) resumes from the checkpoint
and finishes feature B.

Run from the repository root:
    python chapters/module-05/examples/run_example.py
"""

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from harness.agent import AgentHarness  # noqa: E402
from harness.checkpoints import CheckpointManager  # noqa: E402
from harness.context import ContextManager  # noqa: E402
from harness.events import EventLog, TickClock  # noqa: E402
from harness.inventory import InventoryItem, TaskInventory  # noqa: E402
from harness.permissions import AutoApprove, PermissionPolicy, Rule  # noqa: E402
from harness.providers import MockModel  # noqa: E402
from harness.sandbox import WorkspaceSandbox, workspace_tools  # noqa: E402
from harness.state import SessionState, derive_state  # noqa: E402
from harness.tools import ToolRegistry  # noqa: E402

WORK = Path("examples-tmp-m05")


def build(script):
    sandbox = WorkspaceSandbox()
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    return AgentHarness(
        model=MockModel(script),
        registry=registry,
        policy=PermissionPolicy([Rule("*_file", "allow", ""), Rule("list_files", "allow", "")]),
        approvals=AutoApprove(),
        context=ContextManager(system_prompt="session state demo"),
        sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
    )


def main() -> None:
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir()

    inventory = TaskInventory(
        WORK / "inventory.json",
        items=[
            InventoryItem("feature-a", "Write feature-a.md"),
            InventoryItem("feature-b", "Write feature-b.md"),
        ],
    )

    # --- Session 1: do A, get interrupted before B ---
    session1 = build([
        {"tool_calls": [{"name": "write_file", "arguments": {
            "path": "feature-a.md", "content": "Feature A complete."}}]},
        {"tool_calls": [{"name": "write_file", "arguments": {
            "path": "feature-b.md", "content": "Feature B complete."}}]},
        {"text": "both features written"},
    ])
    result1 = session1.run("Write both features.", interrupt_after=1)
    inventory.update_status("feature-a", "passed", notes="verified in session 1")
    print("--- Session 1 (interrupted) ---")
    print(f"status: {result1.status} | files so far: {list(result1.files)}")
    print(f"inventory: {inventory.stats()}")
    print(f"event log length: {len(session1.events)}")

    # --- Checkpoint: context + pending steps, on disk ---
    manager = CheckpointManager(WORK / "checkpoints")
    checkpoint = manager.capture(
        task_id="two-features", sequence=1, context=session1.context,
        session=SessionState(task_id="two-features", pending_steps=["write feature-b.md"]),
        note="interrupted after feature A",
    )
    manager.save(checkpoint)
    print(f"\ncheckpoint saved: {checkpoint.checkpoint_id} "
          f"({len(checkpoint.context_messages)} messages, pending: {checkpoint.pending_steps})")

    # --- Session 2: fresh harness, empty context, resumes ---
    session2 = build([
        {"tool_calls": [{"name": "write_file", "arguments": {
            "path": "feature-b.md", "content": "Feature B complete."}}]},
        {"text": "both features written"},
    ])
    result2 = session2.resume(manager.load(checkpoint.checkpoint_id))
    inventory.update_status("feature-b", "passed", notes="resumed session completed B")
    print("\n--- Session 2 (resumed from checkpoint, fresh context) ---")
    print(f"status: {result2.status} | files: {list(result2.files)}")
    print(f"inventory: {inventory.stats()}")

    # --- What each session did, derived from logs ---
    print("\n--- Derived state (event log = source of truth) ---")
    for name, harness in [("session1", session1), ("session2", session2)]:
        summary = derive_state(harness.events)
        print(f"{name}: turns={summary['turns']} tool_calls={[c['name'] for c in summary['tool_calls']]}")

    print("\nTakeaway: interruption cost one checkpoint, not the whole task.")
    shutil.rmtree(WORK)


if __name__ == "__main__":
    main()
