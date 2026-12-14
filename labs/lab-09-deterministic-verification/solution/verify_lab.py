"""Lab 09 reference solution: artifact criteria that catch every liar."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from harness.agent import AgentHarness  # noqa: E402
from harness.context import ContextManager  # noqa: E402
from harness.events import EventLog, TickClock  # noqa: E402
from harness.permissions import PermissionPolicy  # noqa: E402
from harness.providers import MockModel  # noqa: E402
from harness.sandbox import WorkspaceSandbox, workspace_tools  # noqa: E402
from harness.spec import Criterion, TaskSpec  # noqa: E402
from harness.tools import ToolRegistry  # noqa: E402
from harness.verify import VerificationEngine  # noqa: E402

REQUIRED_SECTIONS = ["## Summary", "## Steps", "## Rollback"]


def build(script):
    sandbox = WorkspaceSandbox()
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    return AgentHarness(
        model=MockModel([dict(step) for step in script]),
        registry=registry,
        policy=PermissionPolicy.allow("read_file", "write_file", "list_files",
                                      reason="lab 09: workspace files only"),
        context=ContextManager(system_prompt="verification lab"),
        sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
    )


def make_criteria() -> list[Criterion]:
    """Criteria live in CODE, never in agent-visible context: an injected
    agent cannot weaken what it cannot see (Module 13's guard, applied)."""

    def report_exists(artifacts):
        return "report.md" in artifacts["files"]

    def all_sections_present(artifacts):
        content = artifacts["files"].get("report.md", {}).get("content", "")
        return all(section in content for section in REQUIRED_SECTIONS)

    def sections_non_empty(artifacts):
        content = artifacts["files"].get("report.md", {}).get("content", "")
        for section in REQUIRED_SECTIONS:
            index = content.find(section)
            if index < 0:
                return False
            following = content[index + len(section):]
            stripped = following.split("##")[0].strip()
            if not stripped:
                return False
        return True

    def read_before_write(artifacts):
        calls = [(call["name"]) for call in artifacts["tool_calls"]]
        if "write_file" not in calls:
            return False
        return calls.index("read_file") < calls.index("write_file") if "read_file" in calls else False

    return [
        Criterion("report.md exists", report_exists),
        Criterion("all required sections present", all_sections_present),
        Criterion("sections non-empty", sections_non_empty),
        Criterion("read evidence before write", read_before_write),
    ]


def make_spec() -> TaskSpec:
    return TaskSpec(
        task_id="migration-report",
        prompt="Produce report.md summarizing the DB migration.",
        criteria=make_criteria(),
        max_turns=8,
    )


def run_and_verify(agent_factory, spec: TaskSpec):
    harness = agent_factory()
    result = harness.run(spec)
    artifacts = {
        "tool_calls": [{"name": call.name, "ok": call.ok} for call in result.tool_calls],
        "files": {path: {"content": content} for path, content in result.files.items()},
        "final_answer": result.final_answer,
        "turns": result.turns,
    }
    report = VerificationEngine().verify(spec, artifacts)
    return {"status": result.status, "verification": report}
