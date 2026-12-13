"""Lab 08 reference solution: taxonomy, loop detection, diagnosis."""

from __future__ import annotations

from harness.events import EventLog

SCHEMA_MARKERS = ("must be", "missing required", "unknown parameter", "unknown tool")
TRANSIENT_MARKERS = ("429", "rate limit", "timeout", "transient", "connection")


def taxonomy(log: EventLog) -> dict[str, int]:
    counts = {"schema_rejection": 0, "transient_tool_error": 0, "denial": 0,
              "budget_exhaustion": 0}
    for event in log.events():
        kind, data = event.kind, event.data
        if kind == "tool_error":
            error = str(data.get("error", "")).lower()
            if any(marker in error for marker in SCHEMA_MARKERS):
                counts["schema_rejection"] += 1
            else:
                counts["transient_tool_error"] += 1
        elif kind == "permission_denied":
            counts["denial"] += 1
        elif kind == "task_error" and "budget exhausted" in str(data.get("error", "")):
            counts["budget_exhaustion"] += 1
    return counts


def loop_detector(log: EventLog, threshold: int = 3) -> dict[str, int]:
    signatures: dict[str, int] = {}
    for event in log.events("tool_call"):
        key = f"{event.data.get('name')}({sorted(event.data.get('arguments', {}).items())})"
        signatures[key] = signatures.get(key, 0) + 1
    return {key: count for key, count in signatures.items() if count >= threshold}


def token_trajectory(log: EventLog) -> list[int]:
    """Cumulative prompt tokens after each model call."""
    running = 0
    trajectory: list[int] = []
    for event in log.events("model_call"):
        running += int(event.data.get("prompt_tokens", 0))
        trajectory.append(running)
    return trajectory


def diagnose(log: EventLog) -> dict:
    counts = taxonomy(log)
    loops = loop_detector(log)
    trajectory = token_trajectory(log)

    # Distinguish repeated DENIED calls (a permission wall - the policy
    # blocks and the denial never changes behavior) from repeated calls
    # that fail with tool errors (a classic loop pathology).
    denied_signatures = set()
    for event in log.events("permission_denied"):
        denied_signatures.add(event.data.get("tool", ""))
    loops_all_denied = bool(loops) and all(
        signature.split("(")[0] in denied_signatures for signature in loops
    )

    if loops_all_denied and counts["denial"] >= 2:
        verdict = "permission wall"
    elif loops:
        verdict = "loop pathology"
    elif counts["denial"] >= 2:
        verdict = "permission wall"
    elif counts["budget_exhaustion"] or (trajectory and trajectory[-1] > 0 and
                                          len(log.events("turn_start")) >= 6):
        verdict = "budget starvation"
    else:
        verdict = "healthy"

    lines = [f"verdict: {verdict}"]
    lines.append(f"taxonomy: {counts}")
    if loops:
        lines.append(f"loops: {loops} (fix first - loops generate everything else)")
    if trajectory:
        lines.append(f"token trajectory: {trajectory}")
    if counts["denial"]:
        lines.append(f"denials present: {counts['denial']} (check policy vs. task)")
    return {
        "verdict": verdict,
        "taxonomy": counts,
        "loops": loops,
        "token_trajectory": trajectory,
        "report": "\n".join(lines),
    }
