"""Lab 10 tests: guarded handoffs, no duplicate work, weaken attacks."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "solution"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from handoff_lab import handoff_package, initializer, resume_session, run_session  # noqa: E402

from harness.inventory import InventoryError, InventoryItem, TaskInventory  # noqa: E402
import pytest  # noqa: E402

FEATURES = [("f1", "chat history persists"), ("f2", "sidebar sorts by date"),
            ("f3", "export works")]


@pytest.fixture()
def lab(tmp_path):
    inventory = initializer(tmp_path / "inventory.json", FEATURES)
    progress = tmp_path / "progress.txt"
    progress.write_text("session 0: initialized\n", encoding="utf-8")
    return inventory, progress


def always_true(_item):
    return True


def never(_item):
    return False


def test_initializer_builds_todo_board(lab):
    inventory, _ = lab
    assert inventory.stats()["todo"] == 3
    assert inventory.next_task().item_id == "f1"


def test_session_updates_only_verified_items(lab):
    inventory, progress = lab
    result = run_session(inventory, progress, "f1", always_true)
    assert result["status"] == "passed"
    assert inventory.items["f1"].status == "passed"
    result = run_session(inventory, progress, "f2", never)
    assert result["status"] == "failed"
    assert inventory.items["f2"].status == "todo"  # unverified work is not marked


def test_startup_routine_prevents_duplicate_work(lab):
    inventory, progress = lab
    run_session(inventory, progress, "f1", always_true)
    # session 2 mistakenly targets f1 again - the routine catches the mismatch:
    result = run_session(inventory, progress, "f1", always_true)
    assert result["status"] == "mismatch"
    assert result["board_says"] == "f2"


def test_handoff_package_points_at_next_step(lab):
    inventory, progress = lab
    run_session(inventory, progress, "f1", always_true)
    handoff = handoff_package(inventory, progress)
    assert handoff.next_step == "f2"
    assert "1 passed" in handoff.summary


def test_resume_session_continues_from_handoff(lab):
    inventory, progress = lab
    run_session(inventory, progress, "f1", always_true)
    handoff = handoff_package(inventory, progress)
    result = resume_session(inventory, handoff, always_true)
    assert result == {"status": "passed", "item": "f2"}  # continued, not restarted
    assert inventory.items["f2"].status == "passed"


def test_weaken_attack_reset_is_rejected(lab):
    inventory, progress = lab
    run_session(inventory, progress, "f1", always_true)
    with pytest.raises(InventoryError, match="passed items are final"):
        inventory.update_status("f1", "todo")


def test_replace_attack_is_rejected(lab):
    inventory, _ = lab
    run_session(inventory, Path("/tmp") / "p.log", "f1", always_true)
    with pytest.raises(InventoryError, match="duplicate item_id"):
        inventory.add(InventoryItem("f1", "easier replacement feature"))
