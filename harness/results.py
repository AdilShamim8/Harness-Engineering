"""Run results: what a run claimed, what was verified, and how it stopped.

A final answer is not a success. ``outcome`` names what actually happened,
``agent_reported_completion`` records the agent's claim, and
``verified_success`` is true only when acceptance criteria existed and all
of them passed.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .tools import ToolCallRecord
from .verify import VerificationReport

MAX_ERROR_CHARS = 300  # provider error text is logged, so keep it bounded

OUTCOMES = (
    "verified_success",  # the run finished and every acceptance criterion passed
    "failed_verification",  # the run finished and at least one criterion failed
    "agent_reported_completion",  # a final answer, with nothing to verify it against
    "turn_budget_exhausted",  # the loop used all its turns without a final answer
    "model_budget_exhausted",  # the model ran out of responses
    "deadline_exceeded",  # the cooperative run deadline passed
    "model_error",  # a model call raised
    "interrupted",  # stopped on purpose, before the run could finish
    "not_run",
)


@dataclass
class RunResult:
    task_id: str = ""
    success: bool = False
    final_answer: str = ""
    tool_calls: list[ToolCallRecord] = field(default_factory=list)
    files: dict[str, str] = field(default_factory=dict)
    turns: int = 0
    event_count: int = 0
    interrupted: bool = False
    error: str | None = None
    ledger: dict = field(default_factory=dict)
    verification: VerificationReport | None = None
    outcome: str = "not_run"
    agent_reported_completion: bool = False  # the model produced a final answer
    resumed_from: dict = field(default_factory=dict)  # checkpoint summary, for a resumed run

    @property
    def status(self) -> str:
        if self.interrupted:
            return "interrupted"
        if self.verification is not None:
            return "verified" if self.success else "failed_verification"
        return "completed" if self.success else "failed"

    @property
    def verified_success(self) -> bool:
        """True only when acceptance criteria existed and all of them passed."""
        return self.outcome == "verified_success"

    @property
    def policy_violations(self) -> int:
        """Tool calls the permission policy refused."""
        return sum(1 for call in self.tool_calls if call.extra.get("denied"))

    @property
    def tool_failures(self) -> int:
        """Tool calls that failed for reasons other than policy (unknown tool,
        invalid arguments, handler error, exhausted retries, refused repeat)."""
        return sum(1 for call in self.tool_calls if not call.ok and not call.extra.get("denied"))

    @property
    def suppressed_duplicates(self) -> int:
        """Calls skipped because the same side effect already happened."""
        return sum(1 for call in self.tool_calls if call.extra.get("suppressed"))

    @property
    def unknown_outcomes(self) -> int:
        """Calls that timed out and may or may not have taken effect."""
        return sum(1 for call in self.tool_calls if call.extra.get("unknown_outcome"))

    # -- how a run stops ----------------------------------------------------------------

    def stop_interrupted(self, events, *, during: str, after_turns: int) -> None:
        """A deliberate stop: before a turn (``during=""``) or while the named
        tool call was in flight."""
        self.interrupted = True
        self.outcome = "interrupted"
        events.append("interrupted", after_turns=after_turns, during=during)

    def stop_at_deadline(self, events) -> None:
        self.error = f"deadline exceeded after {self.turns} turn(s)"
        self.outcome = "deadline_exceeded"
        events.append("deadline_exceeded", turns=self.turns)

    def stop_on_model_error(self, events, model: str, err: Exception) -> None:
        detail = f"{type(err).__name__}: {err}"[:MAX_ERROR_CHARS]
        self.error = f"model call failed: {detail}"
        self.outcome = "model_error"
        events.append("model_error", model=model, error=detail)
