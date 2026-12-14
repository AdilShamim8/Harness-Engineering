"""State: short-term session state, persistent memory, and derivation
from the event log.

Three layers (Module 05):

1. ``SessionState`` — in-memory working set for one session (messages,
   pending steps, counters). Cheap, volatile.
2. ``PersistentMemory`` — a JSON-file key/value store that survives
   sessions (facts, preferences, learned repository conventions).
3. ``derive_state()`` — event-sourcing helper: rebuild what an agent knew
   at any point by replaying the log. Audit trail and state are the same
   data, not two systems that drift apart (ADR-003).
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from .recovery import TERMINAL_EVENTS


@dataclass
class SessionState:
    """Volatile working state for the current session."""

    task_id: str = ""
    status: str = "pending"  # pending | running | waiting_approval | done | failed | interrupted
    pending_steps: list[str] = field(default_factory=list)
    counters: dict[str, int] = field(default_factory=dict)

    def touch(self, key: str) -> int:
        self.counters[key] = self.counters.get(key, 0) + 1
        return self.counters[key]


class PersistentMemory:
    """Durable key/value memory stored as JSON. Survives session restarts."""

    def __init__(self, path: Path | str) -> None:
        self.path = Path(path)
        self._data: dict = {}
        if self.path.exists():
            self._data = json.loads(self.path.read_text(encoding="utf-8"))

    def get(self, key: str, default=None):
        return self._data.get(key, default)

    def set(self, key: str, value) -> None:
        self._data[key] = value
        self.save()

    def delete(self, key: str) -> None:
        self._data.pop(key, None)
        self.save()

    def keys(self) -> list[str]:
        return sorted(self._data)

    def save(self) -> None:
        """Write atomically: a reader or a crashed process never finds a
        half-written memory file; the previous content stays until the new
        content is complete."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        content = json.dumps(self._data, sort_keys=True, indent=2)
        handle, temp = tempfile.mkstemp(dir=self.path.parent, prefix=f".{self.path.name}.",
                                        suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp, self.path)
        except BaseException:
            Path(temp).unlink(missing_ok=True)
            raise

    def as_dict(self) -> dict:
        return dict(self._data)


def derive_state(event_log) -> dict:
    """Rebuild a summary of agent state by replaying the event log.

    Event-sourced reconstruction: the log is the truth; this shows what a
    fresh session could learn by reading it — exactly the recovery story
    of Module 05 and the long-running pattern of Module 13.

    A tool call has no outcome when it starts, so ``ok`` is read from the
    event that closes the call (``call_seq`` names it): ``True`` for a result
    or for a repeat that was suppressed as a duplicate, ``False`` for an
    error, a refusal or a denial. A call still open when the log ends has
    ``ok=None``. ``outcome`` names the closing event, and
    ``outcome_unknown`` marks a call that timed out and may still have
    taken effect.
    """
    summary: dict = {
        "turns": 0,
        "model_calls": 0,
        "tool_calls": [],
        "errors": [],
        "denied": [],
        "final_answer": None,
    }
    open_calls: dict[int, dict] = {}  # by the sequence number of the ``tool_call`` event
    last_opened: dict | None = None  # logs written before calls were numbered
    for event in event_log.events():
        kind, data = event.kind, event.data
        # Pair each call with the event that closes it...
        if kind == "tool_call":
            call = {"name": data.get("name"), "ok": None, "outcome": "open"}
            summary["tool_calls"].append(call)
            open_calls[event.seq] = call
            last_opened = call
        elif kind in TERMINAL_EVENTS:
            call = open_calls.pop(data["call_seq"], None) if "call_seq" in data else last_opened
            if call is not None:
                call["ok"] = kind in ("tool_result", "duplicate_suppressed")
                call["outcome"] = kind
                if data.get("outcome_unknown"):
                    call["outcome_unknown"] = True
            last_opened = None
        # ...and collect the run-level facts.
        if kind == "turn_start":
            summary["turns"] += 1
        elif kind == "model_call":
            summary["model_calls"] += 1
        elif kind == "tool_error":
            summary["errors"].append(data.get("error", ""))
        elif kind == "permission_denied":
            summary["denied"].append(data.get("tool", ""))
        elif kind == "final_answer":
            summary["final_answer"] = data.get("answer")
    return summary
