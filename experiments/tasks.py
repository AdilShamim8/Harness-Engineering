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

from harness.spec import TaskSpec, file_exists, tool_called  # noqa: E402

TRIALS = 3


def make_tasks() -> list[TaskSpec]:
    """Two task shapes: one the scripted agent does honestly, one it 'claims'."""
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
    return LAZY_SCRIPT
