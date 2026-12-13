#!/usr/bin/env python3
"""Module 13 example: the long-running pattern, end to end, offline.

An initializer session builds the substrate (inventory + progress
record), then two work sessions each pick ONE item, verify it, and
update the inventory the guarded way - including a rejected attempt to
reset a passed item (the guard fires: weakening is impossible by
construction).

Run from the repository root:
    python chapters/module-13/examples/run_example.py
"""

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from harness.inventory import InventoryError, InventoryItem, TaskInventory  # noqa: E402

WORK = Path("examples-tmp-m13")


def initializer_session(inventory: TaskInventory, progress: Path) -> None:
    """Session 0: build the substrate every later session depends on."""
    features = [
        ("f1", "New Chat button starts a fresh conversation"),
        ("f2", "Message history persists across reload"),
        ("f3", "Sidebar lists conversations by date"),
        ("f4", "Deleting a conversation requires confirmation"),
        ("f5", "Model picker switches the active model"),
    ]
    for item_id, description in features:
        inventory.add(InventoryItem(item_id, description))
    progress.write_text(
        "# progress log\n"
        "session 0 (initializer): inventory created (5 features, all todo),\n"
        "init script committed, smoke test green.\n",
        encoding="utf-8",
    )


def work_session(number: int, inventory: TaskInventory, progress: Path,
                 item_id: str, verified: bool) -> None:
    """Session n: startup routine, one item, guarded update, clean state."""
    # routine: ground truth first
    current = inventory.next_task()
    assert current is not None and current.item_id == item_id, f"session {number}: item changed"
    # implement + verify (mock: verification result passed in)
    if verified:
        inventory.update_status(item_id, "passed", notes=f"session {number}: criterion verified")
    with progress.open("a", encoding="utf-8") as fh:
        fh.write(
            f"session {number}: worked on {item_id} "
            f"({'verified and passed' if verified else 'attempted, not passed'});\n"
            f"  smoke test before work: green; left clean state.\n"
        )


def main() -> None:
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir()
    inventory = TaskInventory(WORK / "inventory.json")
    progress = WORK / "progress.txt"

    print("--- session 0: initializer ---")
    initializer_session(inventory, progress)
    print(f"inventory: {inventory.stats()}")
    print(f"progress record created: {progress.name}\n")

    print("--- session 1: one item, verified ---")
    work_session(1, inventory, progress, "f1", verified=True)
    print(f"inventory: {inventory.stats()}")
    print("--- session 2: one item, verified ---")
    work_session(2, inventory, progress, "f2", verified=True)
    print(f"inventory: {inventory.stats()}")

    print("\n--- the guard: a later session tries to weaken f1 ---")
    try:
        inventory.update_status("f1", "todo")  # pretend it 'needs rework'
    except InventoryError as err:
        print(f"REJECTED: {err}")

    print("\n--- final board ---")
    print(inventory.render())
    print("progress record:")
    print(progress.read_text(encoding="utf-8"))
    shutil.rmtree(WORK)
    print("Takeaway: the inventory is guarded against the agent itself;")
    print("statuses move false->true only via verification. Long-running")
    print("work is choreography: initializer, one item per session, clean state.")


if __name__ == "__main__":
    main()
