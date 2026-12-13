"""Lab 10 reference solution: guarded inventory handoffs across sessions."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from harness.inventory import Handoff, InventoryItem, TaskInventory  # noqa: E402


def initializer(inventory_path, features: list[tuple[str, str]]) -> TaskInventory:
    """Session 0: build the guarded inventory (all items todo)."""
    inventory = TaskInventory(inventory_path)
    for item_id, description in features:
        inventory.add(InventoryItem(item_id, description))
    return inventory


def run_session(inventory: TaskInventory, progress_path: Path, item_id: str,
                verify_fn) -> dict:
    """The startup routine: ground truth first, one item, guarded update."""
    current = inventory.next_task()  # reads the board, not memory
    if current is None or current.item_id != item_id:
        return {"status": "mismatch", "board_says": current.item_id if current else None}

    verified = verify_fn(item_id)  # verification sets the truth
    if verified:
        inventory.update_status(item_id, "passed",
                                notes=f"verified by {verify_fn.__name__}")
        note = f"session: passed {item_id} (evidence: {verify_fn.__name__})"
    else:
        note = f"session: attempted {item_id}, verification failed - not marked"
    with Path(progress_path).open("a", encoding="utf-8") as fh:
        fh.write(note + "\n")
    return {"status": "passed" if verified else "failed", "item": item_id}


def handoff_package(inventory: TaskInventory, progress_path: Path) -> Handoff:
    """What session n leaves for session n+1."""
    next_item = inventory.next_task()
    stats = inventory.stats()
    summary = (f"inventory: {stats['passed']} passed, {stats['todo']} todo. "
               f"Progress log: {Path(progress_path).name}")
    return Handoff(
        task_id="long-running",
        summary=summary,
        next_step=next_item.item_id if next_item else "(complete)",
        files_changed=[],
    )


def resume_session(inventory: TaskInventory, handoff: Handoff, verify_fn) -> dict:
    """A fresh session continues from the handoff's next step - not item 1."""
    if handoff.next_step == "(complete)":
        return {"status": "complete", "item": None}
    return run_session(inventory, Path("/tmp") / "progress.log",
                       handoff.next_step, verify_fn)
