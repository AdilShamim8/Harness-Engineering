#!/usr/bin/env python3
"""Reproduce the defects recorded in docs/AUDIT.md (Phase 0 evidence).

Each check prints REPRODUCED or NOT REPRODUCED. Run from the repo root:
    python scripts/dev/reproduce_audit_defects.py

After a defect is fixed, its check flips to NOT REPRODUCED; the regression
tests under tests/ then pin the fixed behavior.
"""

from __future__ import annotations

import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from harness.agent import AgentHarness  # noqa: E402
from harness.checkpoints import Checkpoint, CheckpointManager  # noqa: E402
from harness.permissions import PermissionPolicy  # noqa: E402
from harness.providers import MockModel  # noqa: E402
from harness.retry import RetryController  # noqa: E402
from harness.sandbox import WorkspaceSandbox, workspace_tools  # noqa: E402
from harness.spec import TaskSpec, file_exists  # noqa: E402
from harness.tools import ToolRegistry  # noqa: E402


def report(name: str, reproduced: bool, detail: str) -> None:
    print(f"{'REPRODUCED' if reproduced else 'NOT REPRODUCED':15s} {name}: {detail}")


def d1_default_harness_runs_any_tool() -> None:
    sandbox = WorkspaceSandbox()
    try:
        registry = ToolRegistry()
        for tool in workspace_tools(sandbox):
            registry.register(tool)
        sandbox.write_file("important.txt", "keep me")
        harness = AgentHarness(model=MockModel([
            {"tool_calls": [{"name": "delete_file", "arguments": {"path": "important.txt"}}]},
            {"text": "deleted"},
        ]), registry=registry, sandbox=sandbox)
        result = harness.run("delete nothing")
        leaked = "important.txt" not in result.files
        report("D1 default harness has no permission gate", leaked,
               f"policy={harness.policy!r}; destructive tool ran without any rule")
    finally:
        sandbox.destroy()


def d2_with_timeout_never_times_out() -> None:
    controller = RetryController()
    start = time.monotonic()
    try:
        controller.with_timeout(0.05, time.sleep, 0.4)
        timed_out = False
    except TimeoutError:
        timed_out = True
    elapsed = time.monotonic() - start
    report("D2 with_timeout does not enforce its deadline", not timed_out and elapsed >= 0.3,
           f"timeout=0.05s, call returned after {elapsed:.2f}s, raised={timed_out}")


def d3_metrics_stubs() -> None:
    from harness.evalrun import ConfigMetrics

    flaky = ConfigMetrics(config="x", runs=6, successes=3, total_cost=1.0)
    flaky.failures_by_task = {"t": 1}
    none_ok = ConfigMetrics(config="y", runs=0)
    report("D3a reliability is a 0/1 stub, not a fraction", flaky.reliability == 0.0,
           f"one failed trial of six -> reliability={flaky.reliability}")
    report("D3b cost per success is 0.0 when nothing succeeds",
           ConfigMetrics(config="z", runs=3, total_cost=2.0).cost_per_success == 0.0,
           "3 failures costing $2 -> cost_per_success=0.0 (should be undefined)")
    report("D3c success rate is 0.0 for an empty run", none_ok.success_rate == 0.0,
           "runs=0 -> success_rate=0.0 (should be undefined)")


def d4_resume_drops_criteria_and_budget() -> None:
    sandbox = WorkspaceSandbox()
    try:
        registry = ToolRegistry()
        for tool in workspace_tools(sandbox):
            registry.register(tool)
        policy = PermissionPolicy()
        harness = AgentHarness(model=MockModel([{"text": "done"}]), registry=registry,
                               policy=policy, sandbox=sandbox)
        with tempfile.TemporaryDirectory() as tmp:
            manager = CheckpointManager(tmp)
            manager.save(Checkpoint(checkpoint_id="c1", task_id="t", created_at=0.0,
                                    context_messages=[], system_prompt=""))
            spec = TaskSpec(task_id="t", prompt="write a.txt", criteria=[file_exists("a.txt")],
                            max_turns=2)
            loaded = manager.load("c1")
            result = harness.resume(loaded)
            no_spec_slot = not any(key in loaded.to_dict() for key in ("spec", "criteria"))
            report("D4 resume cannot carry the task spec", no_spec_slot and result.verification is None,
                   f"{len(spec.criteria)} criteria exist but the checkpoint has no field for them; "
                   "verification=None after resume")
    finally:
        sandbox.destroy()


def d5_checkpoint_id_escapes_directory() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        manager = CheckpointManager(base / "checkpoints")
        escaped = base / "escaped.json"
        try:
            manager.save(Checkpoint(checkpoint_id="../escaped", task_id="t", created_at=0.0))
            wrote_outside = escaped.exists()
        except ValueError:
            wrote_outside = False
        report("D5 checkpoint id is used as a file path", wrote_outside,
               f"file written outside the checkpoint directory: {wrote_outside}")


def d6_experiment_ignores_task_script() -> None:
    from experiments.tasks import make_tasks, script_for

    tasks = make_tasks()
    same = script_for(tasks[0].task_id) == script_for(tasks[1].task_id)
    report("D6 experiment factory binds every task to tasks[0]",
           not same, "per-task scripts exist, but the runner never passes the task to the factory")


def d7_temp_workspaces_leak_without_destroy() -> None:
    import glob

    before = set(glob.glob("/tmp/miniharness-workspace-*"))
    for _ in range(3):
        WorkspaceSandbox()  # caller forgets destroy(): the temp dir stays forever
    leaked = set(glob.glob("/tmp/miniharness-workspace-*")) - before
    report("D7 default sandboxes leak temp directories", len(leaked) == 3,
           f"3 sandboxes created, {len(leaked)} temp dirs left behind without destroy()")


def main() -> None:
    d1_default_harness_runs_any_tool()
    d2_with_timeout_never_times_out()
    d3_metrics_stubs()
    d4_resume_drops_criteria_and_budget()
    d5_checkpoint_id_escapes_directory()
    d6_experiment_ignores_task_script()
    d7_temp_workspaces_leak_without_destroy()


if __name__ == "__main__":
    main()
