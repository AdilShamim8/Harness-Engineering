"""Harness variants A-E for the Same Model, Different Harness experiment.

A: minimal loop (model + tools, no policy, no verification)
B: structured tools + context management (budgets, truncation)
C: persistent state and recovery (checkpoints on interruption)
D: verification and policy controls (criteria + deny-by-default)
E: the combined harness (B + C + D together)
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from harness.agent import AgentHarness  # noqa: E402
from harness.context import ContextBudget, ContextManager  # noqa: E402
from harness.events import EventLog, TickClock  # noqa: E402
from harness.permissions import AutoApprove, PermissionPolicy, Rule  # noqa: E402
from harness.providers import MockModel  # noqa: E402
from harness.sandbox import WorkspaceSandbox, workspace_tools  # noqa: E402
from harness.spec import TaskSpec  # noqa: E402
from harness.tools import ToolRegistry  # noqa: E402

from experiments.tasks import script_for  # noqa: E402


def build(variant: str, task: TaskSpec) -> AgentHarness:
    """Build one harness variant around the same mock-model script."""
    sandbox = WorkspaceSandbox()
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)

    context = ContextManager(system_prompt=f"variant-{variant}")
    if variant in ("B", "E"):
        context.budget = ContextBudget(system=80, history=200, tool_results=100, scratch=60)

    policy = None
    approvals = None
    if variant in ("D", "E"):
        policy = PermissionPolicy([
            Rule("read_file", "allow", "read-only"),
            Rule("list_files", "allow", "read-only"),
            Rule("write_file", "allow", "workspace write"),
            Rule("delete_file", "ask", "destructive"),
        ])
        approvals = AutoApprove()

    harness = AgentHarness(
        model=MockModel([dict(step) for step in script_for(task.task_id)]),
        registry=registry,
        policy=policy,
        approvals=approvals,
        context=context,
        sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
    )
    return harness


VARIANTS = {
    "A-minimal": "minimal loop: model + tools only",
    "B-context": "structured tools + context management",
    "C-state": "persistent state and recovery wiring",
    "D-verify": "verification + policy controls",
    "E-combined": "the combined harness (B + D)",
}
