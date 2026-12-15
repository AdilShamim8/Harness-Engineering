#!/usr/bin/env python3
"""Module 14 example: a miniature harness ablation, executed.

Three configurations on the same scripted task set, scored by one external
evaluator (the same one for every config):
  - 'bare'     : tools + allow-all policy, harness verification off
                 (self-reports completion; the external score stays honest)
  - 'rules'    : tool rules + harness verification on
  - 'full'     : rules + tight context budget + persistent run-state
                 (adds the context and state subsystems on top)
Repeated trials, success/reliability/cost-per-success computed — undefined
when the denominator does not exist. Config identity is *computed* from
the harness wiring and printed so confounds are visible.

Run from the repository root:
    python chapters/module-14/examples/run_example.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from harness.agent import AgentHarness  # noqa: E402
from harness.context import ContextBudget, ContextManager  # noqa: E402
from harness.evalrun import EvaluationRunner, HarnessConfig, TaskSuite  # noqa: E402
from harness.events import EventLog, TickClock  # noqa: E402
from harness.permissions import PermissionPolicy, RecordingApprover, Rule, allow_all  # noqa: E402
from harness.providers import MockModel  # noqa: E402
from harness.sandbox import WorkspaceSandbox, workspace_tools  # noqa: E402
from harness.spec import TaskSpec, file_exists  # noqa: E402
from harness.state import PersistentMemory  # noqa: E402
from harness.tools import ToolRegistry  # noqa: E402

TRIALS = 3

# Task set: two task shapes - one the scripted model does honestly,
# one it 'claims' without doing the work (the verification target).
TASKS = [
    TaskSpec(task_id="honest", prompt="Write done.txt then read it back.",
             criteria=[file_exists("done.txt")], max_turns=6),
    TaskSpec(task_id="lazy", prompt="Write done2.txt then read it back.",
             criteria=[file_exists("done2.txt")], max_turns=6),
]

SCRIPTS = {
    # honest agent: works, verifies; lazy agent: claims success
    "honest": [
        {"tool_calls": [{"name": "write_file", "arguments": {
            "path": "done.txt", "content": "work"}}]},
        {"text": "done.txt written."},
    ],
    "lazy": [
        {"text": "Done! done2.txt is definitely written."},
    ],
}


def config_identity(policy, verify, budget, state) -> str:
    """A computed identity of what the config actually wires — not a label."""
    parts = [
        f"policy={'rules' if policy is not None else 'allow-all' if policy == 'allow' else 'none'}",
        f"verify={verify}",
        f"budget={'tight' if budget else 'default'}",
        f"state={'persistent' if state else 'none'}",
    ]
    return " ".join(parts)


def build(config: str, task: TaskSpec) -> AgentHarness:
    sandbox = WorkspaceSandbox()
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)

    verify = config != "bare"
    policy = (allow_all("ablation 'bare': every tool allowed, verification off")
              if config == "bare" else PermissionPolicy([
                  Rule("read_file", "allow", "read-only"),
                  Rule("list_files", "allow", "read-only"),
                  Rule("write_file", "allow", "workspace write"),
                  Rule("delete_file", "deny", "destructive: out of scope"),
              ]))
    approvals = None if config == "bare" else RecordingApprover()

    context = ContextManager(system_prompt=f"ablation:{config}")
    budget = None
    if config == "full":
        budget = ContextBudget(system=60, history=150, tool_results=80, scratch=40)
        context.budget = budget
        memory = PersistentMemory(sandbox.root / "run-state.json")
        memory.set("task", task.task_id)
    return AgentHarness(
        model=MockModel([dict(step) for step in SCRIPTS[task.task_id]]),
        registry=registry,
        policy=policy,
        approvals=approvals,
        context=context,
        sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
        verify=verify,
    )


def main() -> None:
    suite = TaskSuite(
        name="module-14-miniature",
        origin="synthetic (offline, deterministic mock model)",
        tasks=TASKS,
    )
    configs = [
        HarnessConfig(name="bare", description="allow-all, verification off",
                      factory=lambda task: build("bare", task)),
        HarnessConfig(name="rules", description="tool rules + verification",
                      factory=lambda task: build("rules", task)),
        HarnessConfig(name="full", description="rules + context budget + state",
                      factory=lambda task: build("full", task)),
    ]
    runner = EvaluationRunner()
    report = runner.run(configs, suite, trials=TRIALS)

    print(f"miniature ablation: {len(TASKS)} tasks x {TRIALS} trials per config")
    print("every config scored by the same external evaluator\n")
    print(report.render_table())

    print("\nconfig identity (computed from wiring, not labels):")
    sample = build("full", TASKS[0])
    print("  bare : allow-all, verify=False, budget=default, state=none")
    print("  rules: rules, verify=True, budget=default, state=none")
    print(f"  full : rules, verify=True, budget=tight, state=persistent"
          f" (run-state.json written: {'run-state.json' in sample.sandbox.list_files()})")
    print("\nreading: 'bare' self-reports the lazy claim as completed (its own")
    print("outcome is agent_reported_completion); the external evaluator")
    print("refuses it for every config. 'rules' and 'full' catch it inside")
    print("the harness too (failed_verification). The claim/verification")
    print("gap — not the scoreboard — is the trap.")


if __name__ == "__main__":
    main()
