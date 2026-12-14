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

from harness.accounting import cost_per_success  # noqa: E402
from harness.agent import AgentHarness  # noqa: E402
from harness.checkpoints import Checkpoint, CheckpointManager  # noqa: E402
from harness.permissions import PermissionPolicy  # noqa: E402
from harness.providers import HostedProvider, MockModel  # noqa: E402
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
    controller = RetryController(call_timeout=0.05)
    start = time.monotonic()
    outcome = controller.with_retries(time.sleep, 0.4, idempotent=False)
    elapsed = time.monotonic() - start
    report("D2 with_timeout does not enforce its deadline",
           elapsed >= 0.3,
           f"call_timeout=0.05s, the caller is back after {elapsed:.2f}s, "
           f"outcome_unknown={outcome.outcome_unknown}")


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


def d9_sandbox_follows_links_and_removes_any_root() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        (base / "outside.txt").write_text("outside", encoding="utf-8")
        box = WorkspaceSandbox(root=base / "ws")
        try:
            (base / "ws" / "link.txt").symlink_to(base / "outside.txt")
            link_listed = "link.txt" in box.list_files()
        except OSError:
            link_listed = False  # this platform cannot create links
        (base / "project").mkdir()
        (base / "project" / "work.txt").write_text("work", encoding="utf-8")
        project = WorkspaceSandbox(base / "project")
        removed_someone_elses_directory = project.destroy() and not (base / "project").exists()
        report("D9 sandbox follows links and removes any root",
               link_listed or removed_someone_elses_directory,
               f"a link to an outside file is listed as a workspace file: {link_listed}; "
               f"destroy() removed a directory it did not create: {removed_someone_elses_directory}")


def d10_temp_workspaces_leak_without_destroy() -> None:
    import gc

    boxes = [WorkspaceSandbox() for _ in range(3)]  # the caller forgets destroy()
    roots = [box.root for box in boxes]
    del boxes
    gc.collect()
    left = sum(1 for root in roots if root.exists())
    report("D10 default sandboxes leak temp directories", left == 3,
           f"3 sandboxes created and dropped without destroy(): {left} temp dirs left behind")


def main() -> None:
    d1_default_harness_runs_any_tool()
    d2_with_timeout_never_times_out()
    d3_metrics_stubs()
    d4_resume_drops_criteria_and_budget()
    d5_checkpoint_id_escapes_directory()
    d6_experiment_ignores_task_script()
    d9_sandbox_follows_links_and_removes_any_root()
    d10_temp_workspaces_leak_without_destroy()
    d12_hosted_provider_sends_no_key_and_ignores_a_timeout()
    d13_derived_state_never_knows_whether_a_call_succeeded()
    d14_cost_per_success_is_zero_when_nothing_succeeds()


def d12_hosted_provider_sends_no_key_and_ignores_a_timeout() -> None:
    import os
    import urllib.error
    import urllib.request

    seen: dict = {}

    def opener(request, timeout=None):
        seen["authorization"] = request.get_header("Authorization")
        seen["timeout"] = timeout
        raise urllib.error.URLError("this check sends nothing")

    os.environ.update(HARNESS_ALLOW_NETWORK="1", HARNESS_API_KEY="check-value",
                      HARNESS_MODEL_BASE_URL="https://example.invalid", HARNESS_MODEL_NAME="m")
    real_opener = urllib.request.urlopen
    urllib.request.urlopen = opener
    try:
        try:
            HostedProvider(timeout=3).complete([])
        except urllib.error.URLError:
            pass
    finally:
        urllib.request.urlopen = real_opener
    no_key = seen.get("authorization") is None
    report("D12 hosted provider sends no key and fixes its timeout",
           no_key or seen.get("timeout") != 3,
           f"authorization header sent: {not no_key}; the given timeout was used: "
           f"{seen.get('timeout') == 3}")


def d13_derived_state_never_knows_whether_a_call_succeeded() -> None:
    from harness.events import EventLog, TickClock
    from harness.state import derive_state

    log = EventLog(clock=TickClock())
    call = log.append("tool_call", name="write_file")
    log.append("tool_result", name="write_file", ok=True, call_seq=call.seq)
    ok = derive_state(log)["tool_calls"][0]["ok"]
    report("D13 derived state never knows whether a call succeeded", ok is None,
           f"a call that succeeded is derived with ok={ok!r}")


def d14_cost_per_success_is_zero_when_nothing_succeeds() -> None:

    value = cost_per_success([], successes=0)
    report("D14 cost per success is 0.0 when nothing succeeds", value == 0.0,
           f"no successes -> cost_per_success={value!r}")


if __name__ == "__main__":
    main()
