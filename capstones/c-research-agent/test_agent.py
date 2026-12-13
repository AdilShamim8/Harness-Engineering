"""Capstone C tests: multi-session progress, guards, resume-from-handoff."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from agent import handoff, initializer, run_session  # noqa: E402

from harness.inventory import InventoryError  # noqa: E402
import pytest  # noqa: E402


def verified(_item):
    return True


def test_two_sessions_complete_inventory_without_duplicate_work(tmp_path):
    inventory = initializer(tmp_path / "inv.json")
    progress = tmp_path / "progress.txt"
    progress.write_text("", encoding="utf-8")
    assert run_session(inventory, progress, "s1", verified)["status"] == "passed"
    # session 2 mistakenly targets s1 again -> mismatch, no duplicate work:
    mismatch = run_session(inventory, progress, "s1", verified)
    assert mismatch["status"] == "mismatch" and mismatch["board"] == "s2"
    assert run_session(inventory, progress, "s2", verified)["status"] == "passed"


def test_unverified_work_is_not_marked(tmp_path):
    inventory = initializer(tmp_path / "inv.json")
    progress = tmp_path / "progress.txt"
    progress.write_text("", encoding="utf-8")

    def unverified(_):
        return False

    assert run_session(inventory, progress, "s1", unverified)["status"] == "failed"
    assert inventory.items["s1"].status == "todo"


def test_weakening_attempts_rejected(tmp_path):
    inventory = initializer(tmp_path / "inv.json")
    progress = tmp_path / "progress.txt"
    progress.write_text("", encoding="utf-8")
    run_session(inventory, progress, "s1", verified)
    with pytest.raises(InventoryError, match="final"):
        inventory.update_status("s1", "todo")
    with pytest.raises(InventoryError, match="duplicate"):
        inventory.add(InventoryItem_safe := __import__("harness.inventory", fromlist=["InventoryItem"]).InventoryItem("s1", "easier"))


def test_resume_from_handoff_not_restarted(tmp_path):
    inventory = initializer(tmp_path / "inv.json")
    progress = tmp_path / "progress.txt"
    progress.write_text("", encoding="utf-8")
    run_session(inventory, progress, "s1", verified)
    package = handoff(inventory)
    assert package["next_step"] == "s2"
    assert run_session(inventory, progress, package["next_step"], verified)["status"] == "passed"
