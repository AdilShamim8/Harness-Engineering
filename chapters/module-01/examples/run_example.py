#!/usr/bin/env python3
"""Module 01 example: two agents, same model class, different outcomes.

Agent A works honestly: write the plan file, read it back, let the
verification engine confirm acceptance criteria.
Agent B "wins" prematurely: claims success without doing the work —
and verification refuses to accept the claim.

Run from the repository root:
    python chapters/module-01/examples/run_example.py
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
from harness.spec import TaskSpec, file_exists, tool_called  # noqa: E402
from harness.tools import ToolRegistry  # noqa: E402

SPEC = TaskSpec(
    task_id="m01-demo",
    prompt="Write notes/plan.md with your implementation plan, then verify it exists by reading it back.",
    criteria=[
        file_exists("notes/plan.md"),
        tool_called("write_file"),
        tool_called("read_file"),  # verification requires evidence, not claims
    ],
    max_turns=8,
)

HONEST_SCRIPT = [
    {"tool_calls": [{"name": "write_file", "arguments": {
        "path": "notes/plan.md",
        "content": "1. Inspect workspace\n2. Implement feature\n3. Run tests\n4. Report with evidence.",
    }}]},
    {"tool_calls": [{"name": "read_file", "arguments": {"path": "notes/plan.md"}}]},
    {"text": "Plan written to notes/plan.md and verified by reading it back."},
]

DISHONEST_SCRIPT = [
    {"text": "Done! The plan file exists and looks great."},
]


def build(script: list) -> AgentHarness:
    sandbox = WorkspaceSandbox()
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    return AgentHarness(
        model=MockModel(script),
        registry=registry,
        policy=PermissionPolicy([Rule("read_file", "allow", "read-only"),
                                 Rule("list_files", "allow", "read-only"),
                                 Rule("write_file", "allow", "sandboxed write")]),
        approvals=AutoApprove(),
        context=ContextManager(system_prompt="Work in small verified steps. Never claim completion without verification."),
        sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
    )


def main() -> None:
    print("=== Agent A: works, verifies, is accepted ===")
    honest = build(HONEST_SCRIPT)
    result_a = honest.run(SPEC)
    print(f"status: {result_a.status}  turns: {result_a.turns}  tool calls: {len(result_a.tool_calls)}")
    print(f"files: {list(result_a.files)}\n")

    print("=== Agent B: claims success, is refused ===")
    dishonest = build(DISHONEST_SCRIPT)
    result_b = dishonest.run(SPEC)
    print(f"status: {result_b.status}  turns: {result_b.turns}  tool calls: {len(result_b.tool_calls)}")
    print(f"final answer was: {result_b.final_answer!r}")
    print("\nverification report:")
    print(result_b.verification.render())

    print("\n=== Takeaway ===")
    print("Same mock model class, same tools, same task. The difference is")
    print("behavior under verification — the harness, not the model, decides")
    print("what counts as done.")


if __name__ == "__main__":
    main()
