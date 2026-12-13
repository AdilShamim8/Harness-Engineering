"""Task inventory: the durable work ledger for long-running agents.

Anthropic's long-running-agent pattern (see research/SOURCES.md): a JSON
inventory of features/tasks with status, owned by the harness — not the
model. The agent may only *update status*, never delete or weaken
entries: "It is unacceptable to remove or edit tests because this could
lead to missing or buggy functionality." That rule is enforced here in
code (Module 13).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

STATUSES = ("todo", "in_progress", "passed", "failed")
AGENT_MUTABLE = {"todo", "in_progress", "passed"}  # 'failed' is harness-only


class InventoryError(ValueError):
    """An illegal inventory mutation (e.g., the agent trying to weaken a criterion)."""


@dataclass
class InventoryItem:
    item_id: str
    description: str
    status: str = "todo"
    notes: str = ""

    def to_dict(self) -> dict:
        return {"item_id": self.item_id, "description": self.description,
                "status": self.status, "notes": self.notes}


class TaskInventory:
    """JSON-file-backed task inventory."""

    def __init__(self, path: Path | str, items: list[InventoryItem] | None = None) -> None:
        self.path = Path(path)
        self.items: dict[str, InventoryItem] = {}
        if self.path.exists():
            self._load()
        elif items:
            for item in items:
                self.items[item.item_id] = item
            self._save()

    # -- queries ------------------------------------------------------------------

    def next_task(self) -> InventoryItem | None:
        """Highest-priority unfinished item: in_progress first, then todo."""
        for status in ("in_progress", "todo"):
            for item in self.items.values():
                if item.status == status:
                    return item
        return None

    def unfinished(self) -> list[InventoryItem]:
        return [item for item in self.items.values() if item.status in ("todo", "in_progress")]

    def stats(self) -> dict[str, int]:
        counts = dict.fromkeys(STATUSES, 0)
        for item in self.items.values():
            counts[item.status] += 1
        counts["total"] = len(self.items)
        return counts

    # -- mutations (guarded) --------------------------------------------------------

    def update_status(self, item_id: str, status: str, notes: str = "") -> InventoryItem:
        if status not in AGENT_MUTABLE:
            raise InventoryError(
                f"status '{status}' is not agent-mutable; allowed: {sorted(AGENT_MUTABLE)}"
            )
        item = self.items.get(item_id)
        if item is None:
            raise InventoryError(f"unknown item '{item_id}' — inventories are append-only; you cannot add criteria silently")
        if item.status == "passed" and status != "passed":
            # Passed criteria are frozen: weakening them is how agents hide gaps.
            raise InventoryError(
                f"item '{item_id}' already passed — passed items are final and cannot be reset"
            )
        item.status = status
        if notes:
            item.notes = notes
        self._save()
        return item

    def add(self, item: InventoryItem) -> InventoryItem:
        if item.item_id in self.items:
            raise InventoryError(f"duplicate item_id '{item.item_id}'")
        if item.status not in STATUSES:
            raise InventoryError(f"invalid status '{item.status}'")
        self.items[item.item_id] = item
        self._save()
        return item

    # -- persistence -----------------------------------------------------------------

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"version": 1, "items": [item.to_dict() for item in self.items.values()]}
        self.path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")

    def _load(self) -> None:
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        for raw in payload.get("items", []):
            self.items[raw["item_id"]] = InventoryItem(**raw)

    def render(self) -> str:
        """Human/agent-readable progress board."""
        lines = [f"task inventory ({self.stats()})"]
        for item in self.items.values():
            mark = {"passed": "[x]", "failed": "[!]", "in_progress": "[~]", "todo": "[ ]"}[item.status]
            lines.append(f"  {mark} {item.item_id}: {item.description}")
        return "\n".join(lines)


@dataclass
class Handoff:
    """What a session leaves behind for the next one (session handoff)."""

    task_id: str
    summary: str
    next_step: str
    files_changed: list[str] = field(default_factory=list)

    def render(self) -> str:
        return (
            f"# Session handoff — {self.task_id}\n"
            f"{self.summary}\n\nNext step: {self.next_step}\n"
            f"Files changed: {', '.join(self.files_changed) or '(none)'}"
        )
