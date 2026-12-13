"""Lab 01 starter scaffold: implement the TODOs to make the tests pass.

The reference solution is solution/solution.py - do not read it until
you have a working loop of your own (or you only learn recognition).
"""

from __future__ import annotations

from dataclasses import dataclass, field

MAX_DUPLICATE_CALLS = 3


@dataclass
class RunTrace:
    turns: int = 0
    tool_calls: list[tuple[str, dict]] = field(default_factory=list)
    events: list[tuple[str, dict]] = field(default_factory=list)

    def event(self, kind: str, **data) -> None:
        self.events.append((kind, data))


def run(scripted_model, tools: dict, max_turns: int = 8,
        acceptance=None) -> tuple[str, str, RunTrace]:
    """TODO(1): loop until a text-only response or the turn budget.

    Each iteration:
      - call scripted_model() to get the next response
      - if it has no tool_calls: this is the final answer (see TODO(3))
      - otherwise execute each call, append observations as events,
        and handle unknown tools per the README (TODO(2))
    """
    trace = RunTrace()
    call_counts: dict[tuple[str, str], int] = {}

    for turn in range(1, max_turns + 1):
        trace.turns = turn
        trace.event("turn_start", turn=turn)
        response = scripted_model()

        # TODO(1): if no tool_calls -> final answer path.
        #   - record a final_answer event
        #   - TODO(3): if acceptance is given and fails -> "failed: verification"
        #   - otherwise return ("completed", answer, trace)
        raise NotImplementedError("implement the loop (see README learner tasks)")

        # TODO(2): for each tool call:
        #   - count (name, sorted-args) signatures; abort with
        #     "failed: loop detected" at MAX_DUPLICATE_CALLS (perform step)
        #   - unknown tool -> observation "TOOL ERROR: unknown tool '<name>'"
        #   - handler exception -> observation "TOOL ERROR: <type>: <msg>"

    return "failed: budget", "", trace
