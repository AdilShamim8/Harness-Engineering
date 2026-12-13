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
from dataclasses import dataclass, field
from pathlib import Path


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
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self._data, sort_keys=True, indent=2), encoding="utf-8")

    def as_dict(self) -> dict:
        return dict(self._data)


def derive_state(event_log) -> dict:
    """Rebuild a summary of agent state by replaying the event log.

    Event-sourced reconstruction: the log is the truth; this shows what a
    fresh session could learn by reading it — exactly the recovery story
    of Module 05 and the long-running pattern of Module 13.
    """
    summary: dict = {
        "turns": 0,
        "model_calls": 0,
        "tool_calls": [],
        "errors": [],
        "denied": [],
        "final_answer": None,
    }
    for event in event_log.events():
        kind = event.kind
        if kind == "turn_start":
            summary["turns"] += 1
        elif kind == "model_call":
            summary["model_calls"] += 1
        elif kind == "tool_call":
            summary["tool_calls"].append({"name": event.data.get("name"), "ok": event.data.get("ok")})
        elif kind == "tool_error":
            summary["errors"].append(event.data.get("error", ""))
        elif kind == "permission_denied":
            summary["denied"].append(event.data.get("tool", ""))
        elif kind == "final_answer":
            summary["final_answer"] = event.data.get("answer")
    return summary
