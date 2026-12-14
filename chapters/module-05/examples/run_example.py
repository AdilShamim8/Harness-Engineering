#!/usr/bin/env python3
"""Module 05 example: crash, checkpoint, resume — end to end.

Session 1: an agent starts a two-feature task and is interrupted after
feature A. One ``harness.checkpoint()`` saves the conversation together
with what makes the resumed run the *same* run: the task and its
acceptance criteria, the turns already used, and the calls that finished.
Session 2: a FRESH harness (empty context, the same workspace) resumes
from the checkpoint, finishes feature B and is verified against the
original criteria.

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
from harness.permissions import PermissionPolicy  # noqa: E402
from harness.providers import MockModel  # noqa: E402
from harness.sandbox import WorkspaceSandbox, workspace_tools  # noqa: E402
from harness.spec import TaskSpec, file_exists  # noqa: E402
from harness.state import SessionState, derive_state  # noqa: E402
from harness.tools import ToolRegistry  # noqa: E402

WORK = Path("examples-tmp-m05")


def build(script, workspace_root):
    """A harness over one workspace. Only file reading, listing and writing
    are allowed; ``delete_file`` is registered but has no allow rule."""
    sandbox = WorkspaceSandbox(root=workspace_root)
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    return AgentHarness(
        model=MockModel([dict(step) for step in script]),
        registry=registry,
        policy=PermissionPolicy.allow("read_file", "write_file", "list_files",
                                      reason="example: workspace files only"),
        context=ContextManager(system_prompt="session state demo"),
        sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
    )


def main() -> None:
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir()

    spec = TaskSpec(
        task_id="two-features", prompt="Write both features.", max_turns=4,
        criteria=[file_exists("feature-a.md"), file_exists("feature-b.md")],
    )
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
    ], WORK / "workspace")
    result1 = session1.run(spec, interrupt_after=1)
    inventory.update_status("feature-a", "passed", notes="written in session 1")
    print("--- Session 1 (interrupted) ---")
    print(f"status: {result1.status} | outcome: {result1.outcome} "
          f"| files so far: {list(result1.files)}")
    print(f"inventory: {inventory.stats()}")
    print(f"event log length: {len(session1.events)}")

    # --- Checkpoint: the conversation plus what the resumed run must know ---
    manager = CheckpointManager(WORK / "checkpoints")
    checkpoint = session1.checkpoint(
        manager, sequence=1,
        session=SessionState(task_id="two-features", pending_steps=["write feature-b.md"]),
        note="interrupted after feature A",
    )
    print("\n--- Checkpoint ---")
    print(f"saved: {checkpoint.checkpoint_id}")
    print(f"messages: {len(checkpoint.context_messages)} | pending steps: "
          f"{checkpoint.pending_steps}")
    print(f"turns used: {checkpoint.turns_completed} of {spec.max_turns}")
    print("acceptance criteria: " + ", ".join(
        f"{criterion['kind']}({', '.join(repr(value) for value in criterion['params'].values())})"
        for criterion in checkpoint.spec["criteria"]))
    print(f"workspace (stored as a path, not as files): {checkpoint.workspace_root}")

    # --- Session 2: fresh harness, empty context, the same workspace, resumes ---
    session2 = build([
        {"tool_calls": [{"name": "write_file", "arguments": {
            "path": "feature-b.md", "content": "Feature B complete."}}]},
        {"text": "both features written"},
    ], checkpoint.workspace_root)
    result2 = session2.resume(manager.load(checkpoint.checkpoint_id))
    inventory.update_status("feature-b", "passed", notes="verified in the resumed session")
    print("\n--- Session 2 (resumed from checkpoint, fresh context) ---")
    print(f"status: {result2.status} | outcome: {result2.outcome} "
          f"| files: {list(result2.files)}")
    print(f"turns used this session: {result2.turns}")
    print(result2.verification.render())
    print(f"inventory: {inventory.stats()}")

    # --- What each session did, derived from logs ---
    print("\n--- Derived state (event log = source of truth) ---")
    for name, harness in [("session1", session1), ("session2", session2)]:
        summary = derive_state(harness.events)
        print(f"{name}: turns={summary['turns']} "
              f"tool_calls={[c['name'] for c in summary['tool_calls']]}")

    print("\nTakeaway: the interruption cost one checkpoint file, not the whole "
          "task — and the resumed run was still held to the original criteria.")
    shutil.rmtree(WORK)


if __name__ == "__main__":
    main()
