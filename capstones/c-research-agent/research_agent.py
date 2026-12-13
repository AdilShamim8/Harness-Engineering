"""Capstone C: long-running research agent (offline, deterministic)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from harness.inventory import InventoryItem, TaskInventory  # noqa: E402

RESEARCH_TASKS = [
    ("s1", "Collect primary sources on harness engineering"),
    ("s2", "Summarize findings into notes/findings.md"),
    ("s3", "Write verified report.md with citations"),
]


def initializer(inventory_path):
    inventory = TaskInventory(inventory_path)
    for item_id, description in RESEARCH_TASKS:
        inventory.add(InventoryItem(item_id, description))
    return inventory


def run_session(inventory, progress_path, item_id, verify_fn):
    """Startup routine: ground truth -> one item -> verify -> guarded update."""
    current = inventory.next_task()
    if current is None or current.item_id != item_id:
        return {"status": "mismatch", "board": current.item_id if current else None}
    if not verify_fn(item_id):
        with open(progress_path, "a", encoding="utf-8") as fh:
            fh.write(f"session: attempted {item_id}, not verified - not marked\n")
        return {"status": "failed", "item": item_id}
    inventory.update_status(item_id, "passed", notes=f"verified: {verify_fn.__name__}")
    with open(progress_path, "a", encoding="utf-8") as fh:
        fh.write(f"session: passed {item_id}\n")
    return {"status": "passed", "item": item_id}


def handoff(inventory):
    next_item = inventory.next_task()
    return {"next_step": next_item.item_id if next_item else "(complete)",
            "stats": inventory.stats()}
