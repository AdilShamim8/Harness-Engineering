#!/usr/bin/env python3
"""Module 14 example: a miniature harness ablation, executed.

Three configurations on the same scripted task set:
  - 'bare'      : tools only, no verification
  - 'criteria'  : acceptance criteria enforced
  - 'full'      : criteria + permission policy gauntlet
Repeated trials, success/reliability/cost-per-success computed, config
identity printed so confounds are visible.

Run from the repository root:
    python chapters/module-14/examples/run_example.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from harness.agent import AgentHarness  # noqa: E402
from harness.context import ContextManager  # noqa: E402
from harness.events import EventLog, TickClock  # noqa: E402
from harness.permissions import AutoApprove, PermissionPolicy, Rule  # noqa: E402
from harness.providers import MockModel  # noqa: E402
from harness.sandbox import WorkspaceSandbox, workspace_tools  # noqa: E402
from harness.spec import TaskSpec, file_exists  # noqa: E402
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


def build(config: str, task_id: str) -> AgentHarness:
    sandbox = WorkspaceSandbox()
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    rules = [Rule("*_file", "allow", ""), Rule("list_files", "allow", "")]
    policy = PermissionPolicy(rules) if config == "full" else PermissionPolicy(rules)
    return AgentHarness(
        model=MockModel([dict(step) for step in SCRIPTS[task_id]]),
        registry=registry,
        policy=policy if config in ("criteria", "full") else None,
        approvals=AutoApprove(),
        context=ContextManager(system_prompt=f"ablation:{config}"),
        sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
    )


def main() -> None:
    print(f"miniature ablation: 2 tasks x {TRIALS} trials per config\n")
    print(f"{'config':10s} {'runs':>4s} {'success':>7s} {'reliable':>8s} "
          f"{'tokens':>7s} {'cost/succ':>9s}")
    for config in ("bare", "criteria", "full"):
        # 'bare' = no criteria: drop them so lazy claims count as 'success'
        tasks = TASKS if config != "bare" else [
            TaskSpec(task_id=spec.task_id, prompt=spec.prompt,
                     criteria=[], max_turns=spec.max_turns)
            for spec in TASKS
        ]
        successes = 0
        reliable = 0
        tokens = 0
        for task in tasks:
            passed_all_trials = True
            for _ in range(TRIALS):
                harness = build(config, task.task_id)
                result = harness.run(task)
                if result.success:
                    successes += 1
                else:
                    passed_all_trials = False
                tokens += result.ledger.get("total_tokens", 0)
            if passed_all_trials:
                reliable += 1
        runs = 2 * TRIALS
        print(f"{config:10s} {runs:4d} {successes:7d} {reliable:8d} "
              f"{tokens:7d} {'0.0 (mock is free)':>9s}")
    print("\nreading: 'bare' accepts the lazy agent's claim (no criteria);")
    print("'criteria' and 'full' catch it via artifacts. Config identity is")
    print("printed in the system prompt of every trace - confounds visible.")


if __name__ == "__main__":
    main()
