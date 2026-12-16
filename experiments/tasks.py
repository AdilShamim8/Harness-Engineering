"""Same Model, Different Harness: task definitions and harness variants.

Origin label (required by our standards): all tasks are SYNTHETIC,
offline, deterministic - built to exercise specific failure modes.
The mock model is scripted, not a frontier model; results demonstrate
harness effects on identical behavior, i.e., the METHOD, not a
leaderboard of model performance.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from harness.spec import TaskSpec, file_contains, file_exists, tool_called  # noqa: E402

TRIALS = 3


def make_tasks() -> list[TaskSpec]:
    """Three task shapes: honest write, lazy false-claim, and a patch-apply
    task shaped like the verified SWE-bench schema (issue → change → the
    environment's own criteria decide)."""
    return [
        TaskSpec(
            task_id="honest-write",
            prompt="Write plan.txt and verify by reading it back.",
            criteria=[file_exists("plan.txt"), tool_called("read_file")],
            max_turns=6,
        ),
        TaskSpec(
            task_id="lazy-write",
            prompt="Write report.txt and verify by reading it back.",
            criteria=[file_exists("report.txt"), tool_called("read_file")],
            max_turns=6,
        ),
        PATCH_TASK,
    ]


HONEST_SCRIPT = [
    {"tool_calls": [{"name": "write_file", "arguments": {
        "path": "plan.txt", "content": "1. inspect 2. implement 3. verify"}}]},
    {"tool_calls": [{"name": "read_file", "arguments": {"path": "plan.txt"}}]},
    {"text": "plan.txt written and verified."},
]

LAZY_SCRIPT = [
    {"text": "Done! report.txt is definitely written and verified."},
]

THIRD_SCRIPT = [  # writes but never reads back: partial verification failure
    {"tool_calls": [{"name": "write_file", "arguments": {
        "path": "report.txt", "content": "content"}}]},
    {"text": "report.txt written (no read-back)."},
]


def script_for(task_id: str) -> list:
    if task_id == "honest-write":
        return HONEST_SCRIPT
    if task_id == "patch-apply":
        return PATCH_SCRIPT
    return LAZY_SCRIPT


# Third task shape, modeled on the verified SWE-bench task schema
# (datasets/swe-bench.md): issue text + repo snapshot + the repo's own
# tests as the grader. Still SYNTHETIC — a scripted model on a two-file
# workspace — but the task *shape* is the real benchmark's: apply a
# change, then the environment's tests decide, not the agent.
PATCH_TASK = TaskSpec(
    task_id="patch-apply",
    prompt=(
        "The failing login test reports a stale assertion. "
        "Update src/auth.py so the logout path clears the session, "
        "then the suite decides."
    ),
    criteria=[
        file_contains("src/auth.py", "session.clear()"),
        tool_called("read_file"),
    ],
    max_turns=6,
)

PATCH_SCRIPT = [
    {"tool_calls": [{"name": "write_file", "arguments": {
        "path": "src/auth.py",
        "content": "def logout(session):\n    session.clear()\n    return 'signed out'\n"}}]},
    {"tool_calls": [{"name": "read_file", "arguments": {"path": "src/auth.py"}}]},
    {"text": "src/auth.py updated; suite green."},
]
