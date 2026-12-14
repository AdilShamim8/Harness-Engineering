"""Lab 05 tests: checkpoint recovery, persistent memory, audit detector."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "solution"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from state_lab import (  # noqa: E402
    MemoryBook,
    audit,
    build,
    resume_from,
    run_with_recovery,
)

from harness.checkpoints import CheckpointManager  # noqa: E402
from harness.events import EventLog, TickClock  # noqa: E402
from harness.inventory import InventoryItem, TaskInventory  # noqa: E402
from harness.spec import TaskSpec, file_exists  # noqa: E402

FULL_SCRIPT = [
    {"tool_calls": [{"name": "write_file", "arguments": {"path": "a.txt", "content": "1"}}]},
    {"tool_calls": [{"name": "write_file", "arguments": {"path": "b.txt", "content": "2"}}]},
    {"text": "both files written"},
]
RESUME_SCRIPT = [
    {"tool_calls": [{"name": "write_file", "arguments": {"path": "b.txt", "content": "2"}}]},
    {"text": "both files written"},
]


def make_spec(tmp_path=None):
    return TaskSpec(task_id="two-step", prompt="write a and b",
                    criteria=[file_exists("a.txt"), file_exists("b.txt")], max_turns=8)


def test_interrupt_capture_and_resume_finishes(tmp_path):
    manager = CheckpointManager(tmp_path / "cps")
    harness = build(FULL_SCRIPT)
    report = run_with_recovery(harness, make_spec(), manager, interrupt_after=1)
    assert report["status"] == "interrupted"
    assert report["files_so_far"] == ["a.txt"]
    assert report["context_messages_saved"] >= 2
    # The checkpoint carries the task itself, not just the conversation.
    assert report["criteria_saved"] == 2
    assert report["turns_completed"] == 1

    # A fresh harness: empty context, but the workspace the checkpoint names.
    outcome = resume_from(manager, lambda root=None: build(RESUME_SCRIPT, workspace_root=root))
    assert outcome["status"] == "verified"
    assert outcome["outcome"] == "verified_success"
    assert outcome["verified"] is True
    assert outcome["files"] == ["a.txt", "b.txt"]
    assert outcome["resumed_from"] == "two-step-cp001"


def test_resume_into_an_empty_workspace_fails_verification(tmp_path):
    """A checkpoint names the workspace; it does not contain the files."""
    manager = CheckpointManager(tmp_path / "cps")
    run_with_recovery(build(FULL_SCRIPT), make_spec(), manager, interrupt_after=1)

    # The factory ignores the recorded root, so this harness gets a new workspace.
    outcome = resume_from(manager, lambda root=None: build(RESUME_SCRIPT))
    assert outcome["status"] == "failed_verification"
    assert outcome["files"] == ["b.txt"]  # a.txt from session 1 is not here
    assert outcome["verified"] is False


def test_resume_without_checkpoint_redoes_work(tmp_path):
    """The break-step scenario: no checkpoint -> the fresh session restarts."""
    harness = build(FULL_SCRIPT)
    result = harness.run(make_spec(), interrupt_after=1)
    assert result.interrupted

    fresh = build(FULL_SCRIPT)  # starts the WHOLE task over (no resume())
    fresh.run(make_spec())
    a_writes = sum(1 for e in fresh.events.events("tool_call")
                   if e.data["name"] == "write_file"
                   and e.data["arguments"].get("path") == "a.txt")
    assert a_writes == 1  # session 2 rewrote a.txt: duplicated work


def test_memory_book_survives_sessions(tmp_path):
    session_one = MemoryBook(tmp_path / "memory.json")
    session_one.remember("preferred_style", "concise")
    session_one.remember("repo_owner", "acme")

    session_two = MemoryBook(tmp_path / "memory.json")  # fresh process, same disk
    assert session_two.recall("preferred_style") == "concise"
    assert session_two.recall("repo_owner") == "acme"
    assert sorted(session_two.keys()) == ["preferred_style", "repo_owner"]


def test_audit_catches_unevidenced_passed(tmp_path):
    inventory = TaskInventory(tmp_path / "inventory.json")
    inventory.add(InventoryItem("f1", "write the report"))
    inventory.update_status("f1", "passed", notes="agent claims done")

    empty_log = EventLog(clock=TickClock())  # no tool_result evidence at all
    report = audit(inventory, empty_log)
    assert report["problems"] and report["problems"][0]["flag"] == "UNVERIFIED"


def test_audit_passes_with_evidence(tmp_path):
    inventory = TaskInventory(tmp_path / "inventory.json")
    inventory.add(InventoryItem("f1", "write the report"))

    log = EventLog(clock=TickClock())
    log.append("tool_result", name="write_file", ok=True)

    inventory.update_status("f1", "passed", notes="verified")
    report = audit(inventory, log)
    assert report["problems"] == []
