"""Replay: re-experience a run from its event log.

Replay is how harness teams debug: the event log fully determines what
happened, so you can re-render any run, diff two runs, and assert that
two executions of the same task behaved identically (regression testing
for agents — Module 10 and the determinism guarantee in CI).
"""

from __future__ import annotations

from .events import EventLog
from .state import derive_state


def replay(log: EventLog) -> str:
    """Render a human-readable timeline from an event log."""
    lines = [f"replay: {len(log)} events"]
    for event in log.events():
        payload = ", ".join(f"{key}={value}" for key, value in event.data.items())
        lines.append(f"[{event.timestamp}] #{event.seq:03d} {event.kind:20s} {payload}")
    return "\n".join(lines)


def diff_logs(left: EventLog, right: EventLog, keys: tuple[str, ...] = ("kind", "data")) -> list[str]:
    """Semantic diff: sequence of (kind, data) per event. Empty list = identical."""
    def signature(event):
        return tuple((key, tuple(sorted(event.data.items())) if key == "data" else getattr(event, key)) for key in keys)
    signatures_left = [signature(event) for event in left.events()]
    signatures_right = [signature(event) for event in right.events()]
    if signatures_left == signatures_right:
        return []
    problems: list[str] = []
    for index, (one, two) in enumerate(zip(signatures_left, signatures_right, strict=False), start=1):
        if one != two:
            problems.append(f"event #{index} differs: {one} != {two}")
    if len(signatures_left) != len(signatures_right):
        problems.append(f"event count differs: {len(signatures_left)} vs {len(signatures_right)}")
    return problems


def assert_identical(left: EventLog, right: EventLog) -> None:
    """Raise AssertionError when two runs diverge (determinism check)."""
    problems = diff_logs(left, right)
    if problems:
        raise AssertionError("runs are not identical:\n" + "\n".join(problems))


def replay_summary(log: EventLog) -> dict:
    """Machine-readable summary (state derived from the log)."""
    return derive_state(log)
