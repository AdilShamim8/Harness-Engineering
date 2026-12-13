"""Determinism guarantee: identical inputs must produce identical traces.

This is the property that makes harness behavior testable and our
experiments honest (P4 in docs/QUALITY-STANDARDS.md).
"""

from harness.agent import AgentHarness
from harness.context import ContextManager
from harness.events import EventLog, TickClock
from harness.permissions import AutoApprove, PermissionPolicy, Rule
from harness.providers import MockModel
from harness.replay import assert_identical
from harness.sandbox import WorkspaceSandbox, workspace_tools
from harness.spec import TaskSpec, file_exists
from harness.tools import ToolRegistry

SCRIPT = [
    {"tool_calls": [{"name": "list_files", "arguments": {}}]},
    {"tool_calls": [{"name": "write_file", "arguments": {"path": "a.txt", "content": "hello"}}]},
    {"tool_calls": [{"name": "read_file", "arguments": {"path": "a.txt"}}]},
    {"text": "Done and verified."},
]

SPEC = TaskSpec(
    task_id="determinism",
    prompt="create a.txt and verify",
    criteria=[file_exists("a.txt")],
    max_turns=8,
)


def run_once() -> tuple:
    sandbox = WorkspaceSandbox()
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    harness = AgentHarness(
        model=MockModel([dict(step) for step in SCRIPT]),
        registry=registry,
        policy=PermissionPolicy([Rule("*_file", "allow", "determinism test"),
                                 Rule("list_files", "allow", "determinism test")]),
        approvals=AutoApprove(),
        context=ContextManager(system_prompt="be reliable and deterministic"),
        sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
    )
    result = harness.run(SPEC)
    sandbox.destroy()
    return harness.events, result


def test_two_runs_have_identical_event_logs():
    events_one, result_one = run_once()
    events_two, result_two = run_once()
    assert_identical(events_one, events_two)
    assert events_one.to_jsonl() == events_two.to_jsonl()


def test_two_runs_have_identical_outcomes():
    _, result_one = run_once()
    _, result_two = run_once()
    assert result_one.status == result_two.status
    assert result_one.final_answer == result_two.final_answer
    assert result_one.turns == result_two.turns
    assert result_one.ledger == result_two.ledger
    assert result_one.success is True


def test_jsonl_is_byte_stable():
    _, result = run_once()
    events, _ = run_once()
    assert events.to_jsonl() == events.to_jsonl()  # serialization itself is pure
