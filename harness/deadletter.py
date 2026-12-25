"""Dead-letter handling: park, inspect, replay — never silently drop.

When a tool call exhausts its retries, the run records a ``tool_error`` and
moves on. That is honest, but it is not *durable*: nothing remembers the
failed work once the run ends. Production systems add a **dead-letter
queue** — the parking lot for operations that failed terminally, kept so a
human (or a scheduled job) can inspect them and replay the ones that were
transient after all.

Semantics implemented here (each maps to a production pattern):

* **Park** — a terminal failure is recorded with everything needed to
  understand and reproduce it: tool name, arguments, error, attempts,
  the run_id that produced it, and a monotonic parked-at counter. Parking
  the *same* call twice (same tool + arguments + run) is a no-op — the
  second park would otherwise hide that the first replay failed again.
* **Poison detection** — replaying a parked item that fails *immediately*
  again marks it ``poison``: the item itself is bad (bad arguments, a
  contract mismatch), not the environment. A poison item is never
  auto-replayed again; it needs a human decision (fix the arguments or
  drop the tool). Without this rule, a poison item burns the retry budget
  of every replay cycle forever.
* **Replay** — one parked item is re-executed through the caller's tool
  registry with a fresh retry budget. Success removes it from the queue
  (resolved); terminal failure parks it again with the new error and
  attempt count, and the poison rule decides quarantine.
* **Dropping** — an explicit, logged decision (``dropped`` with a reason),
  never a silent delete: the audit trail keeps the item and the reason it
  was abandoned.

This module is deliberately standalone — it consumes the same
``ToolRegistry``/``RetryController`` primitives the live gauntlet uses, and
it records its own events on the harness event log when one is provided.
"""

from __future__ import annotations

from dataclasses import dataclass

from .events import EventLog
from .retry import RetryController

POISON_THRESHOLD = 2  # parks needed before an item is quarantined as poison


@dataclass
class DeadLetter:
    """One parked failure: everything needed to inspect and replay it."""

    tool: str
    arguments: dict
    error: str
    attempts: int
    run_id: str
    parked_at: int          # monotonic counter, deterministic ordering
    parks: int = 1          # how many times this item has been parked
    status: str = "parked"  # parked | resolved | poison | dropped
    last_error: str = ""

    @property
    def key(self) -> tuple:
        """Identity of the *work item* (not the failure): same tool +
        same arguments in the same run is the same item being retried."""
        return (self.tool, tuple(sorted(self.arguments.items())), self.run_id)

    def to_dict(self) -> dict:
        return {
            "tool": self.tool, "arguments": self.arguments, "error": self.error,
            "attempts": self.attempts, "run_id": self.run_id,
            "parked_at": self.parked_at, "parks": self.parks,
            "status": self.status, "last_error": self.last_error,
        }


@dataclass
class DeadLetterReport:
    """Queue state for humans and tests."""

    parked: list[DeadLetter]
    resolved: list[DeadLetter]
    poison: list[DeadLetter]
    dropped: list[DeadLetter]

    @property
    def total(self) -> int:
        return len(self.parked) + len(self.resolved) + len(self.poison) + len(self.dropped)


class DeadLetterQueue:
    """The parking lot. Durable in the sense that matters for teaching:
    everything that terminally failed is inspectable and replayable, and
    nothing is ever dropped silently."""

    def __init__(self, registry, retry: RetryController | None = None,
                 events: EventLog | None = None) -> None:
        self.registry = registry
        self.retry = retry or RetryController(max_attempts=2)
        self.events = events
        self._parked: dict[tuple, DeadLetter] = {}
        self._resolved: list[DeadLetter] = []
        self._poison: dict[tuple, DeadLetter] = {}
        self._dropped: list[DeadLetter] = []
        self._counter = 0

    # ---------------------------------------------------------------- park

    def park(self, tool: str, arguments: dict, error: str, attempts: int,
             run_id: str = "") -> DeadLetter:
        """Record a terminal failure. Parking the same item again (same key)
        increments its park count instead of duplicating it — a re-parked
        item is the *same* work failing again, which is poison evidence."""
        key = (tool, tuple(sorted(arguments.items())), run_id)
        existing = (self._parked.get(key) or self._poison.get(key))
        if existing is not None:
            existing.parks += 1
            existing.last_error = error
            existing.attempts = attempts
            if existing.parks >= POISON_THRESHOLD and existing.status != "poison":
                existing.status = "poison"
                self._poison[key] = existing
                self._parked.pop(key, None)
                if self.events is not None:
                    self.events.append("dead_letter_poison", tool=tool, parks=existing.parks)
            return existing
        self._counter += 1
        item = DeadLetter(tool=tool, arguments=dict(arguments), error=error,
                          attempts=attempts, run_id=run_id, parked_at=self._counter)
        self._parked[key] = item
        if self.events is not None:
            self.events.append("dead_letter_parked", tool=tool, attempts=attempts,
                               run_id=run_id or None)
        return item

    # ---------------------------------------------------------------- replay

    def replay(self, item: DeadLetter) -> DeadLetter:
        """Re-execute one parked item with a fresh retry budget.

        Success resolves it (out of the queue, into the resolved list).
        Terminal failure re-parks it — same key, so the park count rises
        and the poison rule will quarantine a second failure. Poison items
        are refused loudly: replaying poison automatically is the loop that
        burns retry budgets forever.
        """
        if item.status == "poison":
            raise ValueError(f"item {item.tool} is poison; it needs a human "
                             "decision (fix or drop), not another replay")
        outcome = self.retry.with_retries(
            self.registry.get(item.tool).handler, **item.arguments,
            idempotent=True)
        if outcome.ok:
            item.status = "resolved"
            self._parked.pop(item.key, None)
            self._resolved.append(item)
            if self.events is not None:
                self.events.append("dead_letter_resolved", tool=item.tool,
                                   attempts=outcome.attempts)
            return item
        self.park(item.tool, item.arguments, outcome.error, outcome.attempts,
                  run_id=item.run_id)
        return (self._parked.get(item.key) or self._poison.get(item.key))

    # ---------------------------------------------------------------- drop

    def drop(self, item: DeadLetter, reason: str) -> DeadLetter:
        """Explicit, recorded abandonment — never silent deletion."""
        if not reason.strip():
            raise ValueError("dropping needs a reason; silent drops are the bug "
                             "the DLQ exists to prevent")
        item.status = "dropped"
        item.last_error = reason
        self._parked.pop(item.key, None)
        self._poison.pop(item.key, None)
        self._dropped.append(item)
        if self.events is not None:
            self.events.append("dead_letter_dropped", tool=item.tool, reason=reason)
        return item

    # ---------------------------------------------------------------- report

    def report(self) -> DeadLetterReport:
        return DeadLetterReport(parked=list(self._parked.values()),
                                resolved=list(self._resolved),
                                poison=list(self._poison.values()),
                                dropped=list(self._dropped))

    def parked_items(self) -> list[DeadLetter]:
        return list(self._parked.values())

    def poison_items(self) -> list[DeadLetter]:
        return list(self._poison.values())
