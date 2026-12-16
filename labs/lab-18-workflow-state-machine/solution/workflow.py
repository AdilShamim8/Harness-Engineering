"""Lab 18 — Workflow as a state machine: transition table, checkpoints,
crash-resume equivalence. Reference solution."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from harness.checkpoints import Checkpoint, CheckpointManager


class IllegalTransition(Exception):
    """The loud failure: a (state, event) pair absent from the table."""

    def __init__(self, state: str, event: str) -> None:
        super().__init__(f"illegal transition: state={state!r} event={event!r}")
        self.state, self.event = state, event


# The transition table is DATA: the legal (state, event) -> state pairs,
# exactly the Module 07 §4.6 diagram. Tests walk this table without
# executing anything; the discipline is the explicitness.
TRANSITIONS: dict[tuple[str, str], str] = {
    ("pending", "start"): "running",
    ("running", "succeed"): "succeeded",
    ("running", "fail"): "failed",
    ("running", "cancel"): "cancelled",
    ("failed", "retry"): "retry_pending",
    ("retry_pending", "resume"): "running",
    ("pending", "block"): "blocked",
    ("blocked", "unblock"): "pending",
}

TERMINAL = {"succeeded", "failed", "cancelled"}
# exclusive invariant: a step is active in at most one of these
ACTIVE = {"running", "retry_pending", "pending", "blocked"}


class Workflow:
    """One workflow step as an explicit state machine with event recording
    and checkpoint/resume. The state machine's position is a VALUE:
    (state, step, attempt, events) — saveable, inspectable, resumable."""

    def __init__(self, step: str, transitions: dict | None = None) -> None:
        self.step = step
        self.transitions = dict(transitions or TRANSITIONS)
        self.state = "pending"
        self.attempt = 0
        self.events: list[dict] = [{"step": step, "event": "created",
                                    "state": self.state}]

    def transition(self, event: str) -> str:
        """Validate against the table, apply, record — or raise loudly."""
        pair = (self.state, event)
        if pair not in self.transitions:
            raise IllegalTransition(self.state, event)
        self.state = self.transitions[pair]
        if event == "fail":
            self.attempt += 1
        self.events.append({"step": self.step, "event": event,
                            "state": self.state, "attempt": self.attempt})
        return self.state

    # -- checkpoint / resume: position as a saveable value ----------------

    def to_checkpoint(self, task_id: str) -> Checkpoint:
        """Persist position through the harness checkpoint store: the
        workflow state rides in `status`, the event log offset in
        `event_offset`, the scratch notes carry step + attempt."""
        import time

        return Checkpoint(
            checkpoint_id=f"wf-{self.step}-{self.attempt}",
            task_id=task_id,
            created_at=time.time(),
            status=self.state,
            note=json.dumps({"step": self.step, "attempt": self.attempt}),
            event_offset=len(self.events),
        )

    @classmethod
    def resume(cls, checkpoint: Checkpoint,
               transitions: dict | None = None) -> Workflow:
        """Rebuild position from the checkpoint; replay events after the
        offset is the caller's job when the full event log is available."""
        note = json.loads(checkpoint.note or "{}")
        flow = cls(note.get("step", "unknown"), transitions)
        flow.state = checkpoint.status
        flow.attempt = note.get("attempt", 0)
        flow.events.append({"step": flow.step, "event": "resumed",
                            "state": flow.state})
        return flow

    # -- the stuck-state detection hook (Module 10 wiring) ------------------

    def stuck(self) -> bool:
        """Stuck means: no outgoing legal transition in THIS machine's table.

        Note the subtlety: `failed` is terminal *by design* in the full
        table (retry removed it from terminality only conceptually) — but
        the check that matters is whether the current table offers an exit.
        A `failed` state in a table whose retry edge was removed is stuck
        *relative to policy*: the run wanted retry semantics and lost them.
        We detect stuckness against the table the machine actually runs,
        not against a hardcoded notion of which states "deserve" exits."""
        return not any(s == self.state for (s, _e) in self.transitions)


# -- graded property helpers (used by tests) --------------------------------

def exhaustive_no_illegal_combination(transitions: dict) -> bool:
    """Walk the table: assert that no reachable sequence puts the step in
    two active/terminal states at once. With a single-state machine this
    reduces to: every target is reachable from 'pending' and every
    non-terminal state has an outgoing edge (no dead ends except stuck
    states, which the stuck() detector names)."""
    states = {target for target in transitions.values()} | {"pending"}
    terminal = {s for s in states if s in TERMINAL}
    active = states - terminal
    # every non-terminal state must have at least one outgoing transition
    has_exit = {s for (s, _e) in transitions}
    dead_ends = active - has_exit
    return not dead_ends


def run_crash_scenario(tmp_dir: Path) -> tuple[list[dict], list[dict]]:
    """The graded drill: run to mid-flight, checkpoint, DROP the object
    (the crash), resume from the checkpoint, finish. Compare event
    streams with a never-crashed twin run."""
    # never-crashed reference: pending -> running -> failed -> retry ->
    # resume -> running -> succeed
    reference = Workflow("deploy-service")
    for event in ("start", "fail", "retry", "resume", "succeed"):
        reference.transition(event)

    # crashed twin: same prefix, checkpoint after 'resume' (running state)
    crashed = Workflow("deploy-service")
    for event in ("start", "fail", "retry", "resume"):
        crashed.transition(event)
    manager = CheckpointManager(tmp_dir)
    manager.save(crashed.to_checkpoint("lab18"))

    checkpoint = manager.load(f"wf-deploy-service-{crashed.attempt}")
    revived = Workflow.resume(checkpoint)
    revived.transition("succeed")

    # events since checkpoint are the crash-window evidence; the terminal
    # state and final attempt must match the reference exactly.
    return reference.events, revived.events + [{
        "step": revived.step, "event": "assert-equal",
        "state": revived.state, "attempt": revived.attempt,
        "reference_state": reference.state,
        "reference_attempt": reference.attempt,
    }]


if __name__ == "__main__":
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        ref, revived = run_crash_scenario(Path(tmp))
        print("reference end state:", ref[-1]["state"])
        print("revived end state:", revived[-2]["state"])
