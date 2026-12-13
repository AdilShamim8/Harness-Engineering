"""Structured event recording — the source of truth for agent behavior.

Everything the agent does is appended here: model calls, tool calls,
observations, decisions. State, traces, replay and evaluation all derive
from the event log (ADR-003). Determinism: use :class:`TickClock` so two
identical runs produce byte-identical logs.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


class TickClock:
    """Deterministic logical clock: every call advances one tick."""

    def __init__(self, prefix: str = "tick") -> None:
        self.tick = 0
        self.prefix = prefix

    def now(self) -> str:
        self.tick += 1
        return f"{self.prefix}-{self.tick:04d}"


@dataclass
class Event:
    seq: int
    timestamp: str
    kind: str
    data: dict = field(default_factory=dict)

    def to_json(self) -> str:
        return json.dumps(
            {"seq": self.seq, "timestamp": self.timestamp, "kind": self.kind, "data": self.data},
            sort_keys=True,
        )


class EventLog:
    """Append-only, JSONL-serializable event log."""

    def __init__(self, clock: TickClock | None = None, path: Path | str | None = None) -> None:
        self._events: list[Event] = []
        self.clock = clock or TickClock()
        self.path = Path(path) if path else None

    def append(self, kind: str, **data) -> Event:
        """Record one event. Keyword arguments become the event payload."""
        event = Event(seq=len(self._events) + 1, timestamp=self.clock.now(), kind=kind, data=data)
        self._events.append(event)
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(event.to_json() + "\n")
        return event

    def events(self, kind: str | None = None) -> list[Event]:
        if kind is None:
            return list(self._events)
        return [event for event in self._events if event.kind == kind]

    def tail(self, count: int = 10) -> list[Event]:
        return list(self._events[-count:])

    def kinds(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for event in self._events:
            counts[event.kind] = counts.get(event.kind, 0) + 1
        return counts

    def to_jsonl(self) -> str:
        return "\n".join(event.to_json() for event in self._events) + ("\n" if self._events else "")

    @classmethod
    def from_jsonl(cls, text: str) -> EventLog:
        log = cls(clock=_FrozenClock())
        for line in text.splitlines():
            if not line.strip():
                continue
            raw = json.loads(line)
            log._events.append(Event(raw["seq"], raw["timestamp"], raw["kind"], raw["data"]))
        return log

    def __len__(self) -> int:
        return len(self._events)


class _FrozenClock:
    """Clock used when reconstructing logs: timestamps already recorded."""

    def now(self) -> str:
        return "replayed"
