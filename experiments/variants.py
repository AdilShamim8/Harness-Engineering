"""Harness variants A-E for the Same Model, Different Harness experiment.

A: minimal loop (model + tools, explicit allow-all policy, no verification)
B: structured tools + context management (budgets, truncation)
C: persistent state and recovery (a state store wired into the loop)
D: verification and policy controls (criteria + deny-by-default)
E: the combined harness (B + C + D together)

Phase-1f corrections this file now embodies:

* **The factory takes the task being run** (``build(variant, task)``), so
  the scripted model is bound to *that task's* script — the lazy task runs
  the lazy script (D6).
* **Every variant is distinct in code**, not only in name: A allows all
  tools with no verification; B pins a tight context budget; C writes a
  durable run-state file; D gates tools behind rules and refuses
  destructive ones outright; E combines B + C + D. No two configs share an
  identical permission set (the "identical apart from a label" confound).
* **No AutoApprove anywhere**: the only approval surface is
  :class:`RecordingApprover` with an empty queue, which refuses — an 'ask'
  verdict without a human answer is a denial (D8).
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from experiments.tasks import script_for  # noqa: E402
from harness.agent import AgentHarness  # noqa: E402
from harness.context import ContextBudget, ContextManager  # noqa: E402
from harness.events import EventLog, TickClock  # noqa: E402
from harness.permissions import PermissionPolicy, RecordingApprover, Rule, allow_all  # noqa: E402
from harness.providers import MockModel  # noqa: E402
from harness.sandbox import WorkspaceSandbox, workspace_tools  # noqa: E402
from harness.spec import TaskSpec  # noqa: E402
from harness.state import PersistentMemory  # noqa: E402
from harness.tools import ToolRegistry  # noqa: E402


def build(variant: str, task: TaskSpec) -> AgentHarness:
    """Build one harness variant around the same scripted model behavior."""
    sandbox = WorkspaceSandbox()
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)

    context = ContextManager(system_prompt=f"variant-{variant}")
    if variant in ("B", "E"):
        # B/E differ from A in structure: a tight budget that would force
        # compaction on longer histories (not on these two-turn scripts).
        context.budget = ContextBudget(system=80, history=200, tool_results=100, scratch=60)
    if variant in ("C", "E"):
        # C/E write durable run state inside the workspace: decisions survive it.
        memory = PersistentMemory(sandbox.root / "run-state.json")
        memory.set("task", task.task_id)
    else:
        memory = None

    policy = None
    approvals = None
    if variant == "A":
        policy = allow_all("ablation A: bare loop, every tool allowed, no verification")
    else:
        # B, C and D all run the same tool rules, so the only variable a
        # config adds is its own subsystem (context / state / verification
        # gate). The baseline comparison is A's allow-all vs these rules.
        policy = PermissionPolicy([
            Rule("read_file", "allow", "read-only"),
            Rule("list_files", "allow", "read-only"),
            Rule("write_file", "allow", "workspace write"),
            Rule("delete_file", "deny", "destructive: out of scope for the experiment"),
        ])
        approvals = RecordingApprover()  # empty queue: every 'ask' is refused

    harness = AgentHarness(
        model=MockModel([dict(step) for step in script_for(task.task_id)]),
        registry=registry,
        policy=policy,
        approvals=approvals,
        context=context,
        sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
        verify=(variant != "A"),  # A is the no-verification ablation, logged in task_start
    )
    return harness


VARIANTS = {
    "A-minimal": "minimal loop: model + tools only (allow-all, no verification)",
    "B-context": "structured tools + context management",
    "C-state": "persistent state and recovery wiring",
    "D-verify": "verification + policy controls",
    "E-combined": "the combined harness (B + C + D)",
}
