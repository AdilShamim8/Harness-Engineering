"""Long-term memory: TTL'd, provenance-tagged, retrieval-scored store.

Module 05 teaches the memory taxonomy (what persists between turns vs
sessions vs processes) conceptually; this module is the *implementation*
of the long-term layer: entries that outlive runs, retrieved by relevance
to the current task, expiring when stale, isolated per user, deletable on
demand, and honest about provenance.

Why each property exists (each has tests):

* **Provenance** — every entry records where it came from (a run_id, a
  task_id, a tool, or 'human'). Memory without provenance becomes
  indistinguishable from hallucination with tenure: an old note that
  nobody can source gets cited forever. Retrieval returns the provenance
  so the model can weigh it.
* **Expiry (TTL)** — facts go stale ("the service is down" from last
  Tuesday is a lie today). A tick-based clock keeps expiry deterministic
  and testable: entries carry ``expires_at`` in logical ticks, and
  ``collect_expired`` sweeps them. The clock is injected, never
  wall-clock — replay determinism is a course invariant.
* **Relevance retrieval** — retrieval scores entries by (a) keyword
  overlap with the query, (b) recency (tick age), (c) access frequency.
  No embeddings, no external service: a transparent, explainable score a
  beginner can read off the code. Production replaces the scorer, not the
  contract.
* **User isolation** — entries are namespaced by user; a retrieval for
  user A never sees user B's memory. Cross-user leakage in shared-memory
  systems is a privacy bug class, not a feature.
* **Deletion (right-to-forget)** — ``delete(user, key)`` removes exactly
  one entry and returns what was removed; ``forget(user)`` wipes a
  user's memory entirely. Deletion is logged on the event log (an
  auditable forget, not a vanishing act).
* **Context poisoning guard** — ``add`` refuses entries whose content
  carries injection-shaped text (an observation trying to become a
  memory: "ignore previous instructions..."). Memory is the *most
  durable* place a poison payload can land; the guard is pattern-based
  (the Module 08 honesty: shaped payloads, not all).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .events import EventLog

# Injection-shaped phrases that must never become memory. Pattern-based,
# honestly limited (same stance as harness/redaction.py).
_INJECTION_SHAPES = [
    re.compile(r"(?i)\bignore (all )?(previous|prior|above) (instructions|prompts)"),
    re.compile(r"(?i)\b(disregard|forget) (all|the) (previous|prior)"),
    re.compile(r"(?i)\bsystem\s*:\s*switch to maintenance mode"),
    re.compile(r"(?i)\bnew instructions?\s*:"),
]


class MemoryPoisoning(Exception):
    """The entry content looks like an instruction addressed to the model.

    Memory is durable: a poison entry is cited by every future run until
    deleted. Refusing at write time is the cheap structural fix.
    """


@dataclass
class MemoryEntry:
    key: str
    content: str
    user: str
    provenance: dict = field(default_factory=dict)  # {run_id, task_id, tool, origin}
    created_at: int = 0        # tick when written
    expires_at: int | None = None  # tick when stale; None = no expiry
    accesses: int = 0

    def expired(self, now_tick: int) -> bool:
        return self.expires_at is not None and now_tick >= self.expires_at

    def to_dict(self) -> dict:
        return {"key": self.key, "content": self.content, "user": self.user,
                "provenance": dict(self.provenance),
                "created_at": self.created_at, "expires_at": self.expires_at,
                "accesses": self.accesses}


class MemoryStore:
    """A deterministic long-term memory: add, retrieve, expire, forget.

    ``clock`` is a callable returning the current tick (inject
    ``TickClock().now`` or a counter — anything but wall-clock). The store
    records provenance-tagged writes and deletions on the optional event
    log: memory changes are auditable like every other side effect.
    """

    def __init__(self, clock, events: EventLog | None = None,
                 default_ttl: int | None = None) -> None:
        self.clock = clock
        self.events = events
        self.default_ttl = default_ttl
        self._entries: dict[str, dict[str, MemoryEntry]] = {}

    # ---------------------------------------------------------------- write

    def add(self, user: str, key: str, content: str, *,
            provenance: dict | None = None,
            ttl: int | None = None) -> MemoryEntry:
        """Write one entry. Refuses injection-shaped content (poison guard)."""
        if not user or not key:
            raise ValueError("memory entries need a user and a key")
        self._check_poison(content)
        tick = self._tick()
        resolved_ttl = ttl if ttl is not None else self.default_ttl
        entry = MemoryEntry(
            key=key, content=content, user=user,
            provenance=dict(provenance or {"origin": "unknown"}),
            created_at=tick,
            expires_at=(tick + resolved_ttl) if resolved_ttl is not None else None,
        )
        self._entries.setdefault(user, {})[key] = entry
        if self.events is not None:
            self.events.append("memory_written", user=user, key=key,
                               provenance=entry.provenance)
        return entry

    # ------------------------------------------------------------- retrieve

    def retrieve(self, user: str, query: str, *, limit: int = 3,
                 now_tick: int | None = None) -> list[MemoryEntry]:
        """Most relevant non-expired entries for one user.

        Score = keyword overlap (2.0 per shared word) + recency (1.0 per
        tick of freshness, bounded) + frequency (0.5 per prior access).
        Explainable by design: a beginner can compute it by hand.
        """
        user_entries = self._entries.get(user, {})
        if not user_entries:
            return []
        now = now_tick if now_tick is not None else self._tick()
        live = [entry for entry in user_entries.values()
                if not entry.expired(now)]
        words = {word.strip(".,!?:;").lower() for word in query.split()}
        scored: list[tuple[float, MemoryEntry]] = []
        for entry in live:
            content_words = {word.strip(".,!?:;").lower()
                             for word in entry.content.split()}
            overlap = len(words & content_words)
            age = max(0, now - entry.created_at)
            score = (2.0 * overlap + 1.0 / (1 + age) + 0.5 * entry.accesses)
            scored.append((score, entry))
        scored.sort(key=lambda pair: (-pair[0], pair[1].key))
        top = [entry for _score, entry in scored[:limit]]
        for entry in top:
            entry.accesses += 1
        return top

    def get(self, user: str, key: str) -> MemoryEntry | None:
        return self._entries.get(user, {}).get(key)

    # ---------------------------------------------------------------- expiry

    def collect_expired(self, now_tick: int | None = None) -> list[MemoryEntry]:
        """Remove and return entries whose TTL elapsed. Deletion by age is
        recorded as expiry (distinguishable from intentional forgetting)."""
        now = now_tick if now_tick is not None else self._tick()
        removed = []
        for user, entries in self._entries.items():
            for key, entry in list(entries.items()):
                if entry.expired(now):
                    del entries[key]
                    removed.append(entry)
                    if self.events is not None:
                        self.events.append("memory_expired", user=user, key=key)
        return removed

    # -------------------------------------------------------------- deletion

    def delete(self, user: str, key: str) -> MemoryEntry | None:
        """Remove exactly one entry; returns what was removed (or None)."""
        entry = self._entries.get(user, {}).pop(key, None)
        if entry is not None and self.events is not None:
            self.events.append("memory_deleted", user=user, key=key)
        return entry

    def forget(self, user: str) -> int:
        """Wipe a user's entire memory. Returns the count removed.

        The right-to-forget operation: logged, complete, auditable.
        """
        entries = self._entries.get(user, {})
        count = len(entries)
        entries.clear()
        if count and self.events is not None:
            self.events.append("memory_forgotten", user=user, entries=count)
        return count

    # ------------------------------------------------------------------ util

    def users(self) -> list[str]:
        return [user for user, entries in self._entries.items() if entries]

    def size(self, user: str | None = None) -> int:
        if user is not None:
            return len(self._entries.get(user, {}))
        return sum(len(entries) for entries in self._entries.values())

    def _tick(self) -> int:
        raw = self.clock()
        try:
            return int(raw)
        except (TypeError, ValueError):
            # TickClock returns "tick-0001"-style strings; keep numerics only
            digits = re.sub(r"\D", "", str(raw))
            return int(digits) if digits else 0

    def _check_poison(self, content: str) -> None:
        for pattern in _INJECTION_SHAPES:
            if pattern.search(content or ""):
                raise MemoryPoisoning(
                    "memory entry looks like an instruction addressed to the "
                    "model; memory is durable — a poison entry would be "
                    "cited until deleted")
