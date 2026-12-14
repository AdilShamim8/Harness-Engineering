"""Lab 16 reference solution: regression comparison between harness configs."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from harness.agent import AgentHarness  # noqa: E402
from harness.context import ContextManager  # noqa: E402
from harness.evalrun import EvaluationRunner, HarnessConfig, TaskSuite  # noqa: E402
from harness.events import EventLog, TickClock  # noqa: E402
from harness.permissions import PermissionPolicy, Rule, allow_all  # noqa: E402
from harness.providers import MockModel  # noqa: E402
from harness.sandbox import WorkspaceSandbox, workspace_tools  # noqa: E402
from harness.spec import TaskSpec, file_exists  # noqa: E402
from harness.tools import ToolRegistry  # noqa: E402

HONEST = "honest"
LAZY = "lazy"


def _agent(script, with_policy: bool):
    sandbox = WorkspaceSandbox()
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    rules = [Rule("*_file", "allow", ""), Rule("list_files", "allow", "")]
    return AgentHarness(
        model=MockModel([dict(step) for step in script]),
        registry=registry,
        # "No policy" is now an explicit allow-all: the loop denies by default.
        policy=PermissionPolicy(rules) if with_policy else allow_all("lab 16 ungated baseline"),
        context=ContextManager(system_prompt="regression lab"),
        sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
    )


def script_for(task_id: str):
    path = "a.txt" if task_id == "honest" else "b.txt"
    if task_id == LAZY:
        return [{"text": "Done, definitely written."}]
    return [
        {"tool_calls": [{"name": "write_file", "arguments": {"path": path, "content": "x"}}]},
        {"tool_calls": [{"name": "read_file", "arguments": {"path": path}}]},
        {"text": "written and verified"},
    ]


def suite() -> TaskSuite:
    tasks = []
    for task_id in (HONEST, LAZY):
        path = "a.txt" if task_id == HONEST else "b.txt"
        tasks.append(TaskSpec(
            task_id=task_id, prompt=f"write {path}",
            criteria=[file_exists(path)], max_turns=6,
        ))
    return TaskSuite(name="regression-suite",
                     origin="synthetic (offline, deterministic mock)", tasks=tasks)


def config_factory(name: str):
    def factory():
        task_id = name.split("-", 1)[1]
        with_policy = "policy" in name
        return _agent(script_for(task_id), with_policy)
    return factory


def run_regression(trials: int = 3):
    """Baseline (lazy agent unguarded) vs tweaked (guarded run catches the liar)."""
    configs = [
        HarnessConfig("baseline-honest", "honest agent", config_factory("c-honest")),
        HarnessConfig("baseline-lazy", "lazy agent, no verification", config_factory("c-lazy")),
    ]
    runner = EvaluationRunner()
    return runner.run(configs, suite(), trials=trials)


def compare(report) -> dict:
    """Per-config table + per-task flips + honest verdict."""
    table = {metrics.config: metrics.as_dict() for metrics in report.metrics}
    flips = {}
    for config_name in table:
        outcomes = {}
        for record in report.records:
            if record.config == config_name:
                outcomes.setdefault(record.task_id, []).append(record.success)
        flips[config_name] = {task: all(results) for task, results in outcomes.items()}
    verdict = "regression caught" if any(
        not all_ and config.startswith("baseline-lazy") is False
        for config, tasks in flips.items() for _, all_ in tasks.items()
    ) else "no significant difference"
    return {"table": table, "flips": flips, "verdict": verdict}
