"""Lab 14 tests: single ownership, epoch invalidation, reconciliation."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "solution"))
from coordinator import AgentWork, Coordinator  # noqa: E402

import pytest  # noqa: E402


def test_single_owner_per_epoch():
    coordinator = Coordinator()
    coordinator.assign("tests/", "agent-1")
    with pytest.raises(PermissionError, match="already owned"):
        coordinator.assign("tests/", "agent-2")


def test_same_agent_can_renew():
    coordinator = Coordinator()
    claim = coordinator.assign("src/", "agent-1")
    renewed = coordinator.assign("src/", "agent-1")
    assert renewed == claim


def test_disjoint_resources_run_in_parallel():
    coordinator = Coordinator()
    one = AgentWork("agent-1")
    two = AgentWork("agent-2")
    claim_one = coordinator.assign("src/", "agent-1")
    claim_two = coordinator.assign("tests/", "agent-2")
    assert one.run(coordinator, "src/", claim_one, lambda: "a")["status"] == "done"
    assert two.run(coordinator, "tests/", claim_two, lambda: "b")["status"] == "done"


def test_restart_invalidates_claims():
    coordinator = Coordinator()
    agent = AgentWork("agent-1")
    claim = coordinator.assign("src/", "agent-1")
    assert agent.run(coordinator, "src/", claim, lambda: "first")["status"] == "done"
    coordinator.restart()
    outcome = agent.run(coordinator, "src/", claim, lambda: "stale work")
    assert outcome["status"] == "rejected"  # split-brain prevented
    assert outcome["reason"] == "stale claim"


def test_reconcile_reassigns_orphans():
    coordinator = Coordinator()
    coordinator.assign("src/", "agent-1")
    coordinator.assign("docs/", "agent-2")
    coordinator.restart()  # claims cleared; work must reassign
    # new epoch: fresh agents claim the same resources safely
    claim = coordinator.assign("src/", "agent-3")
    agent = AgentWork("agent-3")
    assert agent.run(coordinator, "src/", claim, lambda: "redone")["status"] == "done"


def test_no_duplicate_execution_after_restart():
    coordinator = Coordinator()
    agent = AgentWork("agent-1")
    claim = coordinator.assign("tests/", "agent-1")
    agent.run(coordinator, "tests/", claim, lambda: "pass-1")
    coordinator.restart()
    agent.run(coordinator, "tests/", claim, lambda: "pass-2")  # rejected
    assert agent.completed == {"tests/": "pass-1"}  # executed exactly once
