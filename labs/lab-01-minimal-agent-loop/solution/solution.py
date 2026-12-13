"""Lab 01 reference solution: the minimal agent loop.

Learners start from STARTER.py; this file is the complete solution,
including the break-step verification rule and the loop-detection guard.
"""

from __future__ import annotations

from dataclasses import dataclass, field

MAX_DUPLICATE_CALLS = 3


@dataclass
class RunTrace:
    """Audit record: what happened, in order."""

    turns: int = 0
    tool_calls: list[tuple[str, dict]] = field(default_factory=list)
    events: list[tuple[str, dict]] = field(default_factory=list)

    def event(self, kind: str, **data) -> None:
        self.events.append((kind, data))


def run(scripted_model, tools: dict, max_turns: int = 8,
        acceptance=None) -> tuple[str, str, RunTrace]:
    """Run the minimal loop against a scripted model.

    scripted_model: callable() -> {"tool_calls": [...]} | {"text": str}
    tools: {name: handler(arguments_dict) -> str}
    Returns (status, answer, trace) where status is one of
    completed / failed: budget / failed: loop detected / failed: verification.
    """
    trace = RunTrace()
    call_counts: dict[tuple[str, str], int] = {}

    for turn in range(1, max_turns + 1):
        trace.turns = turn
        trace.event("turn_start", turn=turn)
        response = scripted_model()

        if not response.get("tool_calls"):
            answer = response.get("text", "")
            trace.event("final_answer", answer=answer)
            if acceptance is not None and not acceptance(trace):
                trace.event("verification", passed=False)
                return "failed: verification", answer, trace
            if acceptance is not None:
                trace.event("verification", passed=True)
            return "completed", answer, trace

        for call in response["tool_calls"]:
            name, arguments = call["name"], call.get("arguments", {})
            trace.event("tool_call", name=name, arguments=arguments)
            signature = (name, repr(sorted(arguments.items())))
            call_counts[signature] = call_counts.get(signature, 0) + 1
            if call_counts[signature] >= MAX_DUPLICATE_CALLS:
                trace.event("loop_detected", name=name)
                return "failed: loop detected", "", trace

            handler = tools.get(name)
            if handler is None:
                observation = f"TOOL ERROR: unknown tool '{name}'"
            else:
                try:
                    observation = str(handler(arguments))
                except Exception as err:  # noqa: BLE001 - errors are observations
                    observation = f"TOOL ERROR: {type(err).__name__}: {err}"
            trace.tool_calls.append((name, arguments))
            trace.event("tool_result", name=name, ok=not observation.startswith("TOOL ERROR"),
                        observation=observation)

    return "failed: budget", "", trace
