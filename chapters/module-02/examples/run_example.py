#!/usr/bin/env python3
"""Module 02 example: the same task, three loop behaviors.

1. Healthy loop:      tool call, verification, clean completion.
2. Thrashing loop:     identical failing call repeated until the turn budget stops it.
3. Interrupted loop:  paused mid-run by cooperative cancellation.

Run from the repository root:
    python chapters/module-02/examples/run_example.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from harness.agent import AgentHarness  # noqa: E402
from harness.context import ContextManager  # noqa: E402
from harness.events import EventLog, TickClock  # noqa: E402
from harness.permissions import AutoApprove, PermissionPolicy, Rule  # noqa: E402
from harness.providers import MockModel  # noqa: E402
from harness.sandbox import WorkspaceSandbox, workspace_tools  # noqa: E402
from harness.spec import TaskSpec, file_exists  # noqa: E402
from harness.tools import ToolRegistry  # noqa: E402


def build(script, max_turns=10):
    sandbox = WorkspaceSandbox()
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    spec = TaskSpec(
        task_id="m02-loop",
        prompt="Write status.md describing the run.",
        criteria=[file_exists("status.md")],
        max_turns=max_turns,
    )
    harness = AgentHarness(
        model=MockModel(script),
        registry=registry,
        policy=PermissionPolicy([Rule("read_file", "allow", ""), Rule("list_files", "allow", ""),
                                 Rule("write_file", "allow", "")]),
        approvals=AutoApprove(),
        context=ContextManager(system_prompt="loop demo"),
        sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
    )
    return harness, spec


def show(name, result, events):
    print(f"--- {name} ---")
    print(f"status: {result.status} | turns: {result.turns} | events: {result.event_count}")
    tool_calls = events.events("tool_call")
    if len(tool_calls) >= 3:
        names = [event.data["name"] for event in tool_calls]
        identical = len({(event.data["name"], str(event.data["arguments"])) for event in tool_calls}) == 1
        print(f"tool calls: {len(tool_calls)} | identical-argument repeats: {identical}")
    if result.error:
        print(f"error: {result.error}")
    print()


def main():
    # 1. Healthy loop
    harness, spec = build([
        {"tool_calls": [{"name": "write_file", "arguments": {
            "path": "status.md", "content": "Run healthy. All checks green."}}]},
        {"text": "status.md written."},
    ])
    result = harness.run(spec)
    show("healthy loop", result, harness.events)

    # 2. Thrashing loop: same failing call, forever, until the budget stops it
    harness, spec = build([
        {"tool_calls": [{"name": "read_file", "arguments": {"path": "missing.txt"}}]},
    ] * 20, max_turns=6)
    result = harness.run(spec)
    show("thrashing loop (turn budget = 6)", result, harness.events)

    # 3. Cooperative interruption after one turn
    harness, spec = build([
        {"tool_calls": [{"name": "write_file", "arguments": {
            "path": "status.md", "content": "partial..."}}]},
        {"text": "never reached in this session"},
    ])
    result = harness.run(spec, interrupt_after=1)
    show("interrupted loop", result, harness.events)

    print("Takeaway: termination states (completed / failed / interrupted) are")
    print("harness decisions. The model only ever proposes the next step.")


if __name__ == "__main__":
    main()
