#!/usr/bin/env python3
"""Module 10 example: debug a failure from its trace, then fix and re-run.

The buggy configuration: a search tool returns a non-actionable error
("not found") -> the model repeats the identical call -> the turn budget
dies. The fix: an actionable error message (tell the model what to do
next) + loop dedup. Same failure, one turn, resolved.

Run from the repository root:
    python chapters/module-10/examples/run_example.py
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
from harness.spec import TaskSpec  # noqa: E402
from harness.tools import Tool, ToolRegistry  # noqa: E402


def build(actionable_errors: bool):
    sandbox = WorkspaceSandbox()
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)

    def search(query: str):
        if query == "q3":
            raise FileNotFoundError("not found: reports/q3.md"
                                    if not actionable_errors else
                                    "reports/q3.md not found - call list_files to see available files, "
                                    "then search an existing name")
        return {"hits": ["reports/q2.md"]}

    registry.register(Tool(
        name="search",
        description="Search documents.",
        input_schema={"query": {"type": "string", "required": True}},
        handler=search,
    ))
    # Model behavior: repeat the failing call until an answer appears.
    script = [{"tool_calls": [{"name": "search", "arguments": {"query": "q3"}}]}] * 6 + \
             [{"text": "Could not find q3; wrote findings for q2."}]
    return AgentHarness(
        model=MockModel(script),
        registry=registry,
        policy=PermissionPolicy([Rule("*_file", "allow", ""), Rule("list_files", "allow", ""),
                                 Rule("search", "allow", "")]),
        approvals=AutoApprove(),
        context=ContextManager(system_prompt="tracing demo"),
        sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
    )


def diagnose(harness) -> str:
    """Error taxonomy from the trace - the debugging workflow."""
    errors = harness.events.events("tool_error")
    calls = harness.events.events("tool_call")
    signatures = {(e.data["name"], str(e.data.get("arguments"))) for e in calls}
    if not errors:
        return "no tool errors in trace"
    return (f"{len(errors)} tool errors; {len(calls)} calls; "
            f"unique call signatures: {len(signatures)} "
            f"({'IDENTICAL REPEATS = loop pathology' if len(signatures) < len(calls) else 'varied'})")


def main() -> None:
    spec = TaskSpec(task_id="m10-debug", prompt="Search for the q3 report.",
                    criteria=[], max_turns=6)

    print("--- Buggy configuration: non-actionable error ---")
    buggy = build(actionable_errors=False)
    result = buggy.run(spec)
    print(f"status: {result.status} | turns: {result.turns}")
    print(f"taxonomy: {diagnose(buggy)}")
    print("first error observation: "
          f"{buggy.events.events('tool_error')[0].data['error'][:60]}...\n")

    print("--- Fixed configuration: actionable error message ---")
    # Same model behavior, but the error observation now tells the model
    # WHAT TO DO NEXT - it adapts after one failure instead of repeating.
    fixed = build(actionable_errors=True)
    adapted_script = [
        {"tool_calls": [{"name": "search", "arguments": {"query": "q3"}}]},  # still fails once
        {"tool_calls": [{"name": "search", "arguments": {"query": "q2"}}]},  # adapts!
        {"tool_calls": [{"name": "write_file", "arguments": {
            "path": "findings.md", "content": "q2 report found; q3 does not exist."}}]},
        {"text": "Wrote findings.md: q3 not found, documented q2 instead."},
    ]
    fixed.model = MockModel(adapted_script)
    result = fixed.run(spec)
    print(f"status: {result.status} | turns: {result.turns}")
    print(f"taxonomy: {diagnose(fixed)}")
    print(f"final answer: {result.final_answer[:70]}...\n")

    print("Takeaway: the trace located the failure layer (tool UX + loop")
    print("pathology); the fix is one actionable sentence. Diagnose from")
    print("traces, classify with a taxonomy, then fix the layer, not the symptom.")


if __name__ == "__main__":
    main()
