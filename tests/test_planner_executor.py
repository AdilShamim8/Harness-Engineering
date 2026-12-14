"""Tests for planner and executor: decomposition, ordering, policy, retries."""

import pytest

from harness.executor import Executor
from harness.permissions import PermissionPolicy, Rule, allow_all
from harness.planner import TemplatePlanner
from harness.retry import RetryController
from harness.sandbox import WorkspaceSandbox, workspace_tools
from harness.tools import Tool, ToolRegistry


def test_template_planner_produces_dependent_steps():
    plan = TemplatePlanner().plan("write a report")
    assert [step.step_id for step in plan.steps] == ["explore", "act", "verify"]
    assert plan.steps[2].depends_on == ["act"]
    assert plan.steps[2].critical


def test_hint_steps_override_templates():
    plan = TemplatePlanner().plan("task", hint_steps=[
        {"step_id": "one", "description": "first", "tool": "read_file", "arguments": {"path": "a"}},
        {"step_id": "two", "description": "second", "depends_on": ["one"]},
    ])
    assert [step.step_id for step in plan.steps] == ["one", "two"]
    assert plan.steps[1].depends_on == ["one"]


def test_topological_order_respects_dependencies():
    plan = TemplatePlanner().plan("t", hint_steps=[
        {"step_id": "c", "description": "c", "depends_on": ["b"]},
        {"step_id": "b", "description": "b", "depends_on": ["a"]},
        {"step_id": "a", "description": "a"},
    ])
    assert [step.step_id for step in plan.topological_order()] == ["a", "b", "c"]


def test_dependency_cycle_detected():
    plan = TemplatePlanner().plan("t", hint_steps=[
        {"step_id": "a", "description": "a", "depends_on": ["b"]},
        {"step_id": "b", "description": "b", "depends_on": ["a"]},
    ])
    with pytest.raises(ValueError):
        plan.topological_order()


def _registry_with_failing_tool(fail_times: int):
    from harness.retry import FlakyOperation

    sandbox = WorkspaceSandbox()
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    flaky = FlakyOperation(fail_times=fail_times)
    registry.register(Tool("flaky_tool", "fails twice", {}, lambda: flaky()))
    return registry, sandbox


def test_executor_runs_steps_with_retries():
    registry, sandbox = _registry_with_failing_tool(1)
    executor = Executor(registry, policy=allow_all("test: retry behaviour only"),
                        retry=RetryController(max_attempts=3, base_delay=0.0))
    plan = TemplatePlanner().plan("t", hint_steps=[
        {"step_id": "flaky", "description": "call flaky", "tool": "flaky_tool"},
    ])
    report = executor.run_plan(plan)
    assert report.all_ok
    assert report.results[0].attempts == 2


def test_executor_denied_steps_fail():
    sandbox = WorkspaceSandbox()
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    executor = Executor(
        registry,
        policy=PermissionPolicy([Rule("read_file", "allow", "")]),  # nothing else allowed
        retry=RetryController(max_attempts=1, base_delay=0.0),
    )
    plan = TemplatePlanner().plan("t", hint_steps=[
        {"step_id": "w", "description": "write", "tool": "write_file",
         "arguments": {"path": "x.txt", "content": "hi"}, "critical": True},
    ])
    report = executor.run_plan(plan)
    assert report.aborted
    assert "denied" in report.abort_reason


def test_executor_skips_dependents_of_failed_steps():
    sandbox = WorkspaceSandbox()
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    executor = Executor(
        registry,
        policy=PermissionPolicy([
            Rule("read_file", "allow", ""),
            Rule("list_files", "allow", ""),
        ]),
        retry=RetryController(max_attempts=1, base_delay=0.0),
    )
    plan = TemplatePlanner().plan("t", hint_steps=[
        {"step_id": "write", "description": "write", "tool": "write_file",
         "arguments": {"path": "x", "content": "y"}},  # not allowed -> fails
        {"step_id": "after", "description": "depends on write", "depends_on": ["write"],
         "tool": "read_file", "arguments": {"path": "x"}},
    ])
    report = executor.run_plan(plan)
    skipped = [result for result in report.results if result.skipped]
    assert len(skipped) == 1
    assert skipped[0].step_id == "after"


def test_executor_events_are_emitted():
    sandbox = WorkspaceSandbox()
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    events: list[tuple] = []
    executor = Executor(registry, policy=allow_all("test: event emission only"),
                        retry=RetryController(max_attempts=1, base_delay=0.0))
    plan = TemplatePlanner().plan("t", hint_steps=[
        {"step_id": "one", "description": "list", "tool": "list_files"},
    ])
    executor.run_plan(plan, on_event=lambda kind, **data: events.append((kind, data)))
    kinds = [event[0] for event in events]
    assert kinds == ["step_start", "step_end"]


def test_executor_unknown_tool_fails_step():
    sandbox = WorkspaceSandbox()
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    executor = Executor(registry, retry=RetryController(max_attempts=1, base_delay=0.0))
    plan = TemplatePlanner().plan("t", hint_steps=[
        {"step_id": "ghost", "description": "ghost tool", "tool": "ghost_tool"},
    ])
    report = executor.run_plan(plan)
    assert not report.all_ok
    assert "unknown tool" in report.results[0].error


def test_executor_without_a_policy_denies_every_step():
    sandbox = WorkspaceSandbox()
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    executor = Executor(registry, retry=RetryController(max_attempts=1, base_delay=0.0))
    plan = TemplatePlanner().plan("t", hint_steps=[
        {"step_id": "read", "description": "read", "tool": "read_file",
         "arguments": {"path": "x.txt"}},
    ])
    report = executor.run_plan(plan)
    assert not report.all_ok
    assert "denied: no rule allows tool 'read_file'" in report.results[0].error
    sandbox.destroy()
