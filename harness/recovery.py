"""Session recovery: what a later session must know to continue *the same run*.

A checkpoint that stores only the chat context loses the task. On resume the
agent would not know what "done" means (no acceptance criteria), how much
budget remains, or which operation was in flight when the process died — and
it might repeat a side effect that already happened.

Two rules make recovery safe:

* **Recovery state comes from the event log, never from memory.** The log is
  the source of truth (ADR-003), so :meth:`RunRecovery.from_events` rebuilds
  the completed calls, the unfinished one and the number of finished turns
  from the events alone. A process that dies can take nothing with it.
* **A repeated side effect is refused, not replayed.** An exact repeat of a
  completed non-idempotent call is suppressed (its earlier result is already
  in the context). A non-idempotent call that was interrupted — or that
  timed out and was abandoned while it might still finish — has an *unknown*
  outcome: it stays refused until someone settles it with
  :meth:`AgentHarness.resolve_pending_operation`, after checking whether the
  effect already happened. The harness cannot guess that (Modules 05, 07).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace

# Events that end a tool call. ``call_seq`` names the ``tool_call`` event.
TERMINAL_EVENTS = ("tool_result", "tool_error", "permission_denied",
                   "duplicate_suppressed", "retry_refused")


def operation_signature(name: str, arguments: object) -> str:
    """Stable identity of a tool call: its name plus its canonical arguments."""
    return json.dumps([name, arguments], sort_keys=True, separators=(",", ":"), default=str)


@dataclass
class RunRecovery:
    """What a resumed run needs to know about the work already done."""

    turns_completed: int = 0
    pending: dict | None = None  # the call in flight: name, arguments, idempotent, signature
    completed: list[dict] = field(default_factory=list)  # successful non-idempotent calls
    tool_calls: list[dict] = field(default_factory=list)  # every call so far: {"name", "ok"}
    refused: set[str] = field(default_factory=set)  # signatures that may not be repeated blindly

    @classmethod
    def from_checkpoint(cls, checkpoint) -> RunRecovery:
        """The state a checkpoint carries into a new session."""
        return cls(
            turns_completed=checkpoint.turns_completed,
            pending=checkpoint.pending_operation,
            completed=[dict(item) for item in checkpoint.completed_operations],
            tool_calls=[dict(item) for item in checkpoint.prior_tool_calls],
            refused=set(checkpoint.refused_operations),
        )

    @classmethod
    def from_events(cls, events: list, base: RunRecovery | None = None) -> RunRecovery:
        """Rebuild the recovery state from the events of one run.

        ``base`` is the state the run started from (a resumed run continues
        it). Logs written before recovery existed still work: a call is paired
        with its result by position when ``call_seq`` is absent.
        """
        state = replace(base) if base is not None else cls()
        state.completed = list(state.completed)
        state.tool_calls = list(state.tool_calls)
        state.refused = set(state.refused)
        start_turns = state.turns_completed
        open_call: dict | None = None
        saw_turn_end = False
        for event in events:
            kind, data = event.kind, event.data
            if kind == "tool_call":
                arguments = data.get("arguments")
                arguments = arguments if isinstance(arguments, dict) else {}
                name = str(data.get("name", ""))
                open_call = {
                    "name": name,
                    "arguments": arguments,
                    "idempotent": bool(data.get("idempotent", True)),
                    "signature": operation_signature(name, arguments),
                }
                state.tool_calls.append({"name": name, "ok": False})
            elif kind in TERMINAL_EVENTS and open_call is not None:
                if kind == "tool_result" and not open_call["idempotent"]:
                    state.completed.append(open_call)
                if kind in ("tool_result", "duplicate_suppressed"):
                    state.tool_calls[-1]["ok"] = True
                if kind == "tool_error" and data.get("outcome_unknown"):
                    # Abandoned, not stopped: the effect may still land.
                    state.refused.add(str(data.get("signature", "")))
                open_call = None
            elif kind == "turn_start" and not saw_turn_end:
                state.turns_completed += 1  # legacy logs: a started turn counts...
            elif kind == "turn_end":
                saw_turn_end = True
                state.turns_completed = max(state.turns_completed,
                                            start_turns + int(data.get("turn", 0)))
            elif kind == "retry_refused":
                state.refused.add(str(data.get("signature", "")))
            elif kind == "pending_resolved":
                signature = str(data.get("signature", ""))
                state.refused.discard(signature)
                settled = None
                if state.pending is not None and state.pending["signature"] == signature:
                    settled = dict(state.pending)
                elif "arguments" in data:
                    settled = {"name": str(data.get("name", "")), "arguments": data["arguments"],
                               "signature": signature}
                if data.get("completed") and settled is not None:
                    state.completed.append(settled)
        if open_call is not None:
            # A call without an end event was in flight when the run stopped.
            state.pending = open_call
            if not saw_turn_end:
                state.turns_completed -= 1  # ...unless the log ends inside it
        return state

    def guard(self, name: str, arguments: dict, idempotent: bool) -> str:
        """Decide whether a call may run: ``""`` (run it), ``"duplicate"``
        (this exact call already completed) or ``"unknown_outcome"`` (an
        earlier attempt was interrupted and may or may not have taken effect)."""
        signature = operation_signature(name, arguments)
        if signature in self.refused:
            return "unknown_outcome"
        if not idempotent and any(done["signature"] == signature for done in self.completed):
            return "duplicate"
        return ""

    def note_completed(self, name: str, arguments: dict, idempotent: bool) -> None:
        """Record a call that ran successfully."""
        if not idempotent:
            self.completed.append({"name": name, "arguments": dict(arguments),
                                   "signature": operation_signature(name, arguments)})

    def refuse(self, signature: str) -> None:
        self.refused.add(signature)

    def seed_refusal(self) -> None:
        """Carry an interrupted non-idempotent call into the session as a refusal."""
        if self.pending is not None and not self.pending["idempotent"]:
            self.refused.add(self.pending["signature"])

    def resolve(self, signature: str, completed: bool) -> None:
        """Settle an interrupted call: it did happen (``completed``) or did not."""
        self.refused.discard(signature)
        if completed and self.pending is not None and self.pending["signature"] == signature:
            self.completed.append(dict(self.pending))
