#!/usr/bin/env python3
"""The ten-step MiniHarness quickstart — one file, end to end.

Steps (exactly the ones the README promises):

 1. define an agent      — a scripted model + the AgentHarness loop
 2. register tools       — typed, schema-validated capabilities
 3. configure permissions— allow-by-rule, deny by default
 4. execute a task       — the loop runs to a final answer
 5. capture events       — the append-only event log is ground truth
 6. persist state        — checkpoint mid-run, durable on disk
 7. controlled failure   — interrupt the run on purpose
 8. recover execution    — resume from the checkpoint, no duplicate effects
 9. evaluate the outcome — acceptance criteria against artifacts
10. execution report     — outcomes, criteria, events, resume facts

Everything runs offline and deterministically: the "model" is a scripted
MockModel, the tools write inside a temporary workspace sandbox, and the
verification criteria are plain predicates over run artifacts. Run it
directly:

    python examples/quickstart.py        # from the repository root

Tool handlers are called with the call's arguments as keyword parameters
(``handler(**arguments)``), so each handler below spells out its own
parameters — the same convention every MiniHarness tool uses.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

# Run-from-anywhere: the example lives in examples/, the harness package in
# the repository root. Inserting the root keeps `python examples/quickstart.py`
# working from any current directory without an install step.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from harness.agent import AgentHarness
from harness.checkpoints import CheckpointManager
from harness.events import EventLog, TickClock
from harness.permissions import PermissionPolicy
from harness.providers import MockModel
from harness.results import RunResult
from harness.sandbox import WorkspaceSandbox
from harness.spec import TaskSpec, file_contains, file_exists, tool_succeeded
from harness.tools import Tool, ToolRegistry

REPORT_BODY = "# Weekly Report\n\nuptime 99.2% - incidents 0 - cost $0"


def build_tools() -> tuple[ToolRegistry, WorkspaceSandbox]:
    """Step 2 — register typed, schema-validated tools.

    ``write_report`` is idempotent (writing the same content twice is
    harmless, so a resumed run never corrupts the file); ``read_files``
    is read-only. Both operate only inside the run's workspace sandbox.
    """
    sandbox = WorkspaceSandbox(root=tempfile.mkdtemp(prefix="quickstart-"))
    registry = ToolRegistry()

    def write_report(path: str, content: str) -> dict:
        sandbox.write_file(path, content)
        return {"written": path}

    def read_files() -> dict:
        return {"files": sorted(sandbox.list_files())}

    registry.register(Tool(
        name="write_report",
        description="Write the weekly report file inside the workspace",
        input_schema={
            "path": {"type": "string", "description": "file name, e.g. report.md"},
            "content": {"type": "string", "description": "the full report text"},
        },
        handler=write_report,
        idempotent=True,
    ))
    registry.register(Tool(
        name="read_files",
        description="List the files the run created (for verification)",
        input_schema={},
        handler=read_files,
        idempotent=True,
    ))
    return registry, sandbox


def build_agent(script: list[dict], system_prompt: str,
                policy: PermissionPolicy, registry: ToolRegistry,
                sandbox: WorkspaceSandbox) -> AgentHarness:
    """Step 1 — an agent is a model plus the loop; the harness is the rest.

    The same workspace sandbox is passed to *both* the tools (via their
    closures) and the harness (so the run result snapshots it and the
    acceptance criteria can verify against real files).
    """
    return AgentHarness(
        model=MockModel(script=script),
        registry=registry,
        policy=policy,
        event_log=EventLog(clock=TickClock()),
        sandbox=sandbox,
        system_prompt=system_prompt,
        max_turns=6,
        verify=True,
    )


def main() -> dict:
    # Steps 1-3: agent, tools, permissions.
    registry, sandbox = build_tools()
    policy = PermissionPolicy.allow(  # step 3: allow-by-rule, deny by default
        "write_report", "read_files",
        reason="quickstart: workspace-scoped tools only",
    )
    spec = TaskSpec(  # the task contract; step 9's criteria are defined here
        task_id="quickstart-1",
        prompt="Write the weekly report to report.md and confirm it exists.",
        criteria=[
            file_exists("report.md"),
            file_contains("report.md", "uptime 99.2%"),
            tool_succeeded("write_report"),
        ],
    )
    harness = build_agent(
        script=[
            {"tool_calls": [{"name": "write_report", "arguments": {
                "path": "report.md", "content": REPORT_BODY}}]},
            {"tool_calls": [{"name": "read_files", "arguments": {}}]},
            {"text": "Report written and listed."},
        ],
        system_prompt="You write the weekly report with the tools provided.",
        policy=policy, registry=registry, sandbox=sandbox,
    )

    # Steps 4 + 7: execute, with the controlled failure (interruption).
    first: RunResult = harness.run(spec, interrupt_after=1)
    print(f"[4/7] first run outcome: {first.outcome}")

    # Step 5: events — the append-only log is the run's ground truth.
    kinds = harness.events.kinds()
    print(f"[5] event kinds: {dict(sorted(kinds.items()))}")

    # Step 6: persist — checkpoint position, criteria, completed calls.
    manager = CheckpointManager(Path(tempfile.mkdtemp(prefix="ckpt-")))
    checkpoint = harness.checkpoint(manager, note="quickstart: mid-run")
    print(f"[6] checkpoint: {checkpoint.checkpoint_id} "
          f"({checkpoint.turns_completed} turns done)")

    # Step 8: recover — a *fresh* harness resumes from the checkpoint; the
    # completed write is guarded by the completed-operations record, so the
    # resumed run lists files instead of re-writing them.
    resumed = build_agent(
        script=[
            {"tool_calls": [{"name": "read_files", "arguments": {}}]},
            {"text": "Report present after resume."},
        ],
        system_prompt="You confirm the report after resume.",
        policy=policy, registry=registry, sandbox=sandbox,
    )
    final: RunResult = resumed.resume(manager.load(checkpoint.checkpoint_id))
    print(f"[8] resumed run outcome: {final.outcome}")

    # Step 9: evaluate — the verification engine already ran the criteria
    # against the run's own artifacts (files snapshot, tool-call records);
    # we re-check the same contract from the artifacts directly, which is
    # exactly what an *external* evaluator would do (Module 09: trust the
    # artifacts, not the agent's claim).
    artifacts = {
        "files": {path: {"content": content}
                  for path, content in final.files.items()},
        "tool_calls": [{"name": call.name, "ok": call.ok}
                       for call in final.tool_calls],
        "final_answer": final.final_answer,
        "turns": final.turns,
    }
    results = spec.passes(artifacts)
    for result in results:
        print(f"[9] criterion {result.name}: {'PASS' if result.passed else 'FAIL'}")

    # Step 10: the execution report.
    report = {
        "task_id": spec.task_id,
        "first_run_outcome": first.outcome,
        "resumed_run_outcome": final.outcome,
        "criteria": {r.name: r.passed for r in results},
        "all_criteria_passed": all(r.passed for r in results),
        "write_call_count": kinds.get("tool_call", 0),
        "checkpoint_id": checkpoint.checkpoint_id,
    }
    print(f"[10] execution report: {report}")
    return report


if __name__ == "__main__":
    main()
