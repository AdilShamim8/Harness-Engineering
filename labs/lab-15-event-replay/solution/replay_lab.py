"""Lab 15 reference solution: replay, diff, regression guards."""

from __future__ import annotations

from collections import Counter

from harness.events import EventLog


def render(log: EventLog) -> str:
    lines = [f"replay: {len(log)} events"]
    for event in log.events():
        payload = ", ".join(f"{key}={value}" for key, value in event.data.items())
        lines.append(f"[{event.timestamp}] #{event.seq:03d} {event.kind:18s} {payload}")
    return "\n".join(lines)


def _signature(event):
    return (event.kind, tuple(sorted(event.data.items())))


def diff(one: EventLog, two: EventLog) -> list[str]:
    """Semantic diff: empty list means identical runs."""
    problems: list[str] = []
    left = [_signature(event) for event in one.events()]
    right = [_signature(event) for event in two.events()]
    for index, (a, b) in enumerate(zip(left, right, strict=False), start=1):
        if a != b:
            problems.append(f"event #{index} differs: {a} != {b}")
    if len(left) != len(right):
        problems.append(f"event count differs: {len(left)} vs {len(right)}")
    return problems


def assert_identical(one: EventLog, two: EventLog) -> None:
    problems = diff(one, two)
    if problems:
        raise AssertionError("runs are not identical:\n" + "\n".join(problems))


def failure_signature(log: EventLog, repeat_threshold: int = 3) -> dict:
    """Compact pathology signature: kind counts + repeated tool-call arguments."""

    def call_key(event) -> str:
        arguments = ", ".join(
            f"{key}={value!r}" for key, value in sorted(event.data.get("arguments", {}).items())
        )
        return f"{event.data.get('name')}({arguments})"

    calls = Counter(call_key(event) for event in log.events("tool_call"))
    return {
        "kinds": dict(Counter(event.kind for event in log.events())),
        "repeated_calls": {sig: n for sig, n in calls.items() if n >= repeat_threshold},
    }


def regression_guard(reference_log: EventLog):
    """Returns a checker: fails if a NEW run repeats the reference pathology."""
    reference = failure_signature(reference_log)

    def check(new_log: EventLog) -> bool:
        """True = regression detected (failure signature present in new run)."""
        signature = failure_signature(new_log)
        return bool(signature["repeated_calls"]) and signature["repeated_calls"] == reference["repeated_calls"]

    return check
