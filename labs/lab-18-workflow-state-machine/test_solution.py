"""Lab 18 tests: transition table, illegal states, crash-resume equivalence."""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "solution"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from workflow import (  # noqa: E402
    TRANSITIONS,
    IllegalTransition,
    Workflow,
    exhaustive_no_illegal_combination,
    run_crash_scenario,
)


def test_illegal_transition_raises_loudly():
    flow = Workflow("deploy-service")
    try:
        flow.transition("succeed")  # pending --succeed--> does not exist
        raised = False
    except IllegalTransition as err:
        raised = True
        assert "pending" in str(err) and "succeed" in str(err)
    assert raised


def test_exhaustive_walk_finds_no_dead_ends():
    """Property 1: every non-terminal state has an outgoing legal transition
    (no unreachable-stuck states without the stuck() detector naming them)."""
    assert exhaustive_no_illegal_combination(TRANSITIONS)


def test_checkpoint_round_trip_restores_position():
    with tempfile.TemporaryDirectory() as tmp:
        flow = Workflow("deploy-service")
        flow.transition("start")
        flow.transition("fail")
        flow.transition("retry")
        from harness.checkpoints import CheckpointManager
        manager = CheckpointManager(Path(tmp))
        manager.save(flow.to_checkpoint("lab18"))
        loaded = manager.load(f"wf-deploy-service-{flow.attempt}")
        revived = Workflow.resume(loaded)
        assert revived.state == "retry_pending"
        assert revived.attempt == flow.attempt
        assert revived.step == "deploy-service"


def test_crash_resume_equivalence():
    """Property 2 — the graded one: crash mid-run, resume from checkpoint,
    finish; the end state and attempt must equal the never-crashed run."""
    with tempfile.TemporaryDirectory() as tmp:
        reference_events, revived_events = run_crash_scenario(Path(tmp))
        reference_end = reference_events[-1]
        assert reference_end["state"] == "succeeded"
        # the resumed run's own last transition event
        revived_last = [e for e in revived_events if e.get("event") == "succeed"][-1]
        assert revived_last["state"] == "succeeded"
        assert revived_last["attempt"] == reference_end["attempt"]


def test_stuck_state_detector_names_the_removal():
    """Break step: removing failed->retry leaves the machine able to reach
    'failed' with no exit — stuck() must name it (relative to the table the
    machine actually runs), while pending (with its start edge intact) is
    not stuck."""
    broken = {k: v for k, v in TRANSITIONS.items()
              if k != ("failed", "retry")}
    flow = Workflow("x", transitions=broken)
    flow.transition("start")
    flow.transition("fail")
    assert flow.state == "failed"
    assert flow.stuck()  # failed with no retry edge: named, not silent
    assert not Workflow("x", transitions=broken).stuck()  # pending has exits


def test_retry_restored_unblocks():
    flow = Workflow("deploy-service")
    for event in ("start", "fail", "retry", "resume", "succeed"):
        flow.transition(event)
    assert flow.state == "succeeded"
    assert flow.attempt == 1  # one failure recorded, then success


def test_events_record_every_move():
    flow = Workflow("deploy-service")
    for event in ("start", "fail", "retry", "resume", "succeed"):
        flow.transition(event)
    recorded = [e["event"] for e in flow.events]
    assert recorded == ["created", "start", "fail", "retry", "resume", "succeed"]
    assert all(e["state"] for e in flow.events)
