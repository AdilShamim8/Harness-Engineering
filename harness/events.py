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
    """Append-only, JSONL-serializable event log.

    ``run_id`` (optional): a stable identifier stamped on every event, so
    logs from different runs can never be silently mixed — the first thing
    any observability pipeline groups by. When set, it rides in each
    event's ``data`` under the key ``run_id`` (one place, not a new
    top-level field) so older JSONL stays readable. Keep it deterministic:
    derive it from facts you control (task id, sequence number), never from
    wall-clock or randomness, or byte-identical replays break.
    """

    def __init__(self, clock: TickClock | None = None, path: Path | str | None = None,
                 run_id: str = "") -> None:
        self._events: list[Event] = []
        self.clock = clock or TickClock()
        self.path = Path(path) if path else None
        self.run_id = run_id

    def set_run_id(self, run_id: str) -> None:
        """Assign the run identity after construction (before first append).

        Raises if events already exist: a run id that changes mid-log is
        exactly the mixing bug the field exists to prevent.
        """
        if self._events:
            raise RuntimeError("run_id must be set before the first event; "
                               f"this log already has {len(self._events)}")
        self.run_id = run_id

    def append(self, kind: str, **data) -> Event:
        """Record one event. Keyword arguments become the event payload."""
        if self.run_id and "run_id" not in data:
            data = {"run_id": self.run_id, **data}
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
        # Restore the run identity from the loaded events so a re-loaded log
        # keeps stamping new appends with the same id (replay continuation).
        if log._events:
            loaded_run_id = log._events[0].data.get("run_id", "")
            if loaded_run_id:
                log.run_id = loaded_run_id
        return log

    def __len__(self) -> int:
        return len(self._events)

    def run_ids(self) -> list[str]:
        """Distinct run ids present in the log.

        A healthy log has exactly one (or none when unset). More than one
        means logs from different runs were concatenated — the mixing bug
        ``run_id`` exists to make detectable.
        """
        seen: list[str] = []
        for event in self._events:
            rid = event.data.get("run_id")
            if rid and rid not in seen:
                seen.append(rid)
        return seen


class _FrozenClock:
    """Clock used when reconstructing logs: timestamps already recorded."""

    def now(self) -> str:
        return "replayed"
