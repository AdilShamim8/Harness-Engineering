"""Tests for the task inventory: the guarded long-running pattern."""

import pytest

from harness.inventory import Handoff, InventoryError, InventoryItem, TaskInventory


@pytest.fixture()
def inventory(tmp_path):
    return TaskInventory(
        tmp_path / "inventory.json",
        items=[
            InventoryItem("f1", "New chat button starts a fresh conversation"),
            InventoryItem("f2", "Message list persists across reloads"),
            InventoryItem("f3", "Settings panel saves preferences"),
        ],
    )


def test_next_task_prefers_in_progress_then_todo(inventory):
    assert inventory.next_task().item_id == "f1"
    inventory.update_status("f2", "in_progress")
    assert inventory.next_task().item_id == "f2"


def test_all_done_means_no_next_task(inventory):
    for item_id in ("f1", "f2", "f3"):
        inventory.update_status(item_id, "passed")
    assert inventory.next_task() is None


def test_update_status_is_persisted(tmp_path):
    path = tmp_path / "inventory.json"
    inventory = TaskInventory(path)
    inventory.add(InventoryItem("f1", "feature"))
    inventory.update_status("f1", "passed", notes="verified e2e")
    reloaded = TaskInventory(path)
    assert reloaded.items["f1"].status == "passed"
    assert reloaded.items["f1"].notes == "verified e2e"


def test_agent_cannot_mark_failed(inventory):
    with pytest.raises(InventoryError):
        inventory.update_status("f1", "failed")


def test_agent_cannot_weaken_passed_criteria(inventory):
    inventory.update_status("f1", "passed")
    with pytest.raises(InventoryError, match="passed items are final"):
        inventory.update_status("f1", "todo")


def test_unknown_items_rejected(inventory):
    with pytest.raises(InventoryError):
        inventory.update_status("ghost", "passed")


def test_duplicate_ids_rejected(tmp_path):
    inventory = TaskInventory(tmp_path / "inventory.json")
    inventory.add(InventoryItem("f1", "first"))
    with pytest.raises(InventoryError):
        inventory.add(InventoryItem("f1", "duplicate"))


def test_stats_and_render(inventory):
    inventory.update_status("f1", "passed")
    assert inventory.stats() == {"todo": 2, "in_progress": 0, "passed": 1, "failed": 0, "total": 3}
    rendered = inventory.render()
    assert "[x] f1" in rendered
    assert "[ ] f2" in rendered


def test_handoff_renders_session_summary():
    handoff = Handoff(task_id="t9", summary="Implemented f1 and f2.", next_step="Start f3",
                      files_changed=["src/chat.py"])
    text = handoff.render()
    assert "f3" in text and "src/chat.py" in text
