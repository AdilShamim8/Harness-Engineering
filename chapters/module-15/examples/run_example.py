#!/usr/bin/env python3
"""Module 15 example: every subsystem in one integration run.

Spec -> loop (typed tools, permissions, budgets) -> verification ->
guarded inventory -> trace. ~80 lines of driver code, only MiniHarness
components - this is the capstone skeleton.

Run from the repository root:
    python chapters/module-15/examples/run_example.py
"""

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from harness.agent import AgentHarness  # noqa: E402
from harness.context import ContextBudget, ContextManager  # noqa: E402
from harness.events import EventLog, TickClock  # noqa: E402
from harness.inventory import InventoryItem, TaskInventory  # noqa: E402
from harness.permissions import AutoApprove, PermissionPolicy, Rule  # noqa: E402
from harness.providers import MockModel  # noqa: E402
from harness.replay import replay  # noqa: E402
from harness.sandbox import WorkspaceSandbox, workspace_tools  # noqa: E402
from harness.spec import TaskSpec, file_exists, tool_called  # noqa: E402
from harness.tools import ToolRegistry  # noqa: E402

WORK = Path("examples-tmp-m15")

SCRIPT = [
    {"tool_calls": [{"name": "list_files", "arguments": {}}]},
    {"tool_calls": [{"name": "write_file", "arguments": {
        "path": "src/report.md", "content": "Integration report: all subsystems exercised."}}]},
    {"tool_calls": [{"name": "read_file", "arguments": {"path": "src/report.md"}}]},
    {"text": "Report written to src/report.md and verified by read-back."},
]


def main() -> None:
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir()

    spec = TaskSpec(
        task_id="m15-integration",
        prompt="Produce src/report.md and verify it.",
        criteria=[file_exists("src/report.md"), tool_called("write_file"), tool_called("read_file")],
        max_turns=8,
        context_notes="Workspace: temp. Reports go under src/.",
    )
    inventory = TaskInventory(WORK / "inventory.json")
    inventory.add(InventoryItem("i1", "src/report.md exists and is verified"))

    sandbox = WorkspaceSandbox(WORK / "workspace")
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)

    harness = AgentHarness(
        model=MockModel([dict(step) for step in SCRIPT]),
        registry=registry,
        policy=PermissionPolicy([
            Rule("read_file", "allow", "read-only"),
            Rule("list_files", "allow", "read-only"),
            Rule("write_file", "allow", "writes under src/",
                 argument_constraint=lambda args: str(args.get("path", "")).startswith("src/")),
        ]),
        approvals=AutoApprove(),
        context=ContextManager(system_prompt="integrated demo", budget=ContextBudget()),
        sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
    )

    result = harness.run(spec)
    if result.success:
        inventory.update_status("i1", "passed", notes="verified in integration run")

    print(f"status: {result.status} | turns: {result.turns} | "
          f"tool calls: {len(result.tool_calls)} | files: {list(result.files)}")
    print(f"verification:\n{result.verification.render()}")
    print(f"\ninventory:\n{inventory.render()}")
    print(f"\ntoken accounting: {result.ledger['total_tokens']} tokens, "
          f"cost ${result.ledger['cost_usd']}")
    print(f"\nevent kinds: {harness.events.kinds()}")
    print("\nfull trace (first 6 events):")
    for line in replay(harness.events).splitlines()[:7]:
        print(f"  {line}")
    shutil.rmtree(WORK)
    print("\nEvery subsystem from modules 02-13 participated in this run.")
    print("Each capstone expands one region of this graph.")


if __name__ == "__main__":
    main()
