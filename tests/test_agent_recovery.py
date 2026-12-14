"""Integration tests for durable recovery: a resumed run is the same run.

Every test here pins a property that plain context-only checkpoints lacked:
the task and its criteria survive, the remaining turn budget is honored,
and a side effect that already happened (or may have happened) is not
repeated.
"""

import pytest

from harness.agent import AgentHarness
from harness.checkpoints import CheckpointManager
from harness.context import ContextManager
from harness.events import EventLog, TickClock
from harness.permissions import PermissionPolicy, Rule
from harness.providers import MockModel
from harness.sandbox import WorkspaceSandbox, workspace_tools
from harness.spec import Criterion, TaskSpec, file_exists, tool_succeeded
from harness.tools import Tool, ToolRegistry

RULES = [Rule("*_file", "allow", "test"), Rule("list_files", "allow", "test"),
         Rule("send_email", "allow", "test")]


def mailbox():
    """A non-idempotent tool with an observable side effect."""
    sent = []
    tool = Tool("send_email", "sends mail (not idempotent)",
                {"to": {"type": "string", "required": True}},
                lambda to: sent.append(to) or {"sent": True}, idempotent=False, risky=True)
    return tool, sent


def build(tmp_path, script, sandbox=None, with_email=True):
    sandbox = sandbox or WorkspaceSandbox(root=tmp_path / "ws")
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    sent = None
    if with_email:
        tool, sent = mailbox()
        registry.register(tool)
    harness = AgentHarness(
        model=MockModel([dict(step) for step in script]),
        registry=registry, policy=PermissionPolicy([Rule(rule.tool, rule.verdict, rule.reason)
                                                    for rule in RULES]),
        context=ContextManager(system_prompt="test"), sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
    )
    harness.sent = sent
    return harness


def two_step_spec(max_turns=4, criteria=None):
    return TaskSpec(
        task_id="two-step", prompt="write a.txt then b.txt", max_turns=max_turns,
        criteria=criteria if criteria is not None else [file_exists("a.txt"), file_exists("b.txt")],
    )


SESSION_ONE = [{"tool_calls": [{"name": "write_file", "arguments": {"path": "a.txt", "content": "1"}}]}]
SESSION_TWO = [
    {"tool_calls": [{"name": "write_file", "arguments": {"path": "b.txt", "content": "2"}}]},
    {"text": "both files written"},
]


def test_checkpoint_carries_the_task_budget_and_history(tmp_path):
    harness = build(tmp_path, SESSION_ONE + SESSION_TWO)
    harness.run(two_step_spec(), interrupt_after=1)
    manager = CheckpointManager(tmp_path / "cps")
    checkpoint = harness.checkpoint(manager, note="stopped after a.txt")

    assert checkpoint.spec["prompt"] == "write a.txt then b.txt"
    assert [c["kind"] for c in checkpoint.spec["criteria"]] == ["file_exists", "file_exists"]
    assert checkpoint.turns_completed == 1
    assert checkpoint.event_offset > 0
    assert checkpoint.pending_operation is None
    assert checkpoint.prior_tool_calls == [{"name": "write_file", "ok": True}]
    assert checkpoint.workspace_root == str(harness.sandbox.root)
    assert harness.events.events("checkpoint_saved")[0].data["checkpoint_id"] == "two-step-cp001"


def test_resume_restores_criteria_and_remaining_budget_and_verifies(tmp_path):
    first = build(tmp_path, SESSION_ONE + SESSION_TWO)
    interrupted = first.run(two_step_spec(), interrupt_after=1)
    assert interrupted.outcome == "interrupted" and not interrupted.success
    manager = CheckpointManager(tmp_path / "cps")
    checkpoint = first.checkpoint(manager)

    second = build(tmp_path, SESSION_TWO, sandbox=first.sandbox)
    result = second.resume(manager.load(checkpoint.checkpoint_id))

    assert result.outcome == "verified_success" and result.verified_success
    assert result.files == {"a.txt": "1", "b.txt": "2"}
    assert result.turns == 2  # turns of this session only
    assert result.resumed_from["checkpoint_id"] == "two-step-cp001"
    assert result.resumed_from["turns_completed"] == 1
    assert result.resumed_from["prior_tool_calls"] == 1
    assert result.resumed_from["criteria_restored"] is True
    assert result.resumed_from["prior_ledger"]["total_tokens"] > 0
    resumed = second.events.events("resumed")[0].data
    assert resumed["criteria_restored"] is True and resumed["turns_completed"] == 1
    assert second.events.events("task_start")[0].data["resumed_from"] == "two-step-cp001"
    assert second.model.calls[0][0]["content"] == "test"  # the restored system prompt


def test_resumed_run_cannot_exceed_the_original_turn_budget(tmp_path):
    looping = [{"tool_calls": [{"name": "list_files", "arguments": {}}]}] * 5
    first = build(tmp_path, looping)
    first.run(two_step_spec(max_turns=2), interrupt_after=1)
    manager = CheckpointManager(tmp_path / "cps")
    checkpoint = first.checkpoint(manager)

    second = build(tmp_path, looping, sandbox=first.sandbox)
    result = second.resume(manager.load(checkpoint.checkpoint_id))
    assert result.turns == 1  # one turn was left, not the spec's full two
    assert "turn budget exhausted after 1 turns" in result.error
    # The run used the turn it had left and is then judged by its criteria.
    assert result.outcome == "failed_verification"


def test_resume_with_no_budget_left_runs_nothing(tmp_path):
    first = build(tmp_path, [{"tool_calls": [{"name": "list_files", "arguments": {}}]}])
    first.run(two_step_spec(max_turns=1))
    manager = CheckpointManager(tmp_path / "cps")
    checkpoint = first.checkpoint(manager)
    assert checkpoint.turns_completed == 1

    second = build(tmp_path, [{"text": "should never be asked"}], sandbox=first.sandbox)
    result = second.resume(manager.load(checkpoint.checkpoint_id))
    assert result.outcome == "turn_budget_exhausted"
    assert "before resume" in result.error
    assert second.events.events("model_call") == []
    assert second.events.events("task_end")[0].data["outcome"] == "turn_budget_exhausted"


def test_resumed_run_does_not_repeat_a_completed_side_effect(tmp_path):
    send = {"tool_calls": [{"name": "send_email", "arguments": {"to": "a@example.com"}}]}
    first = build(tmp_path, [send])
    spec = TaskSpec(task_id="mail", prompt="send one email", max_turns=4,
                    criteria=[tool_succeeded("send_email")])
    first.run(spec, interrupt_after=1)
    assert first.sent == ["a@example.com"]
    manager = CheckpointManager(tmp_path / "cps")
    checkpoint = first.checkpoint(manager)
    assert checkpoint.completed_operations[0]["name"] == "send_email"

    # The model asks for the same email again (a scripted "forgetful" agent).
    second = build(tmp_path, [send, {"text": "sent"}], sandbox=first.sandbox)
    result = second.resume(manager.load(checkpoint.checkpoint_id))

    assert second.sent == []  # this session sent nothing
    assert first.sent == ["a@example.com"]  # the email exists exactly once
    assert result.suppressed_duplicates == 1
    assert result.outcome == "verified_success"  # the earlier call satisfies the criterion
    assert second.events.events("duplicate_suppressed")[0].data["name"] == "send_email"


class SettleBeforeSecondCall:
    """A provider that plays the operator: before its second response it settles
    the interrupted call, as a human would while the agent waits."""

    name = "mock-model-v1"

    def __init__(self, script, completed: bool) -> None:
        self.inner = MockModel([dict(step) for step in script])
        self.completed = completed
        self.harness = None
        self.settled_at = None

    def complete(self, messages, tools=None):
        if self.inner.cursor == 1 and self.settled_at is None:
            self.settled_at = self.harness.resolve_pending_operation(completed=self.completed)
        return self.inner.complete(messages, tools)


@pytest.mark.parametrize("completed, expected_mail", [(False, ["a@example.com"]), (True, [])])
def test_interrupted_side_effect_stays_refused_until_the_operator_settles_it(
        tmp_path, completed, expected_mail):
    send = {"tool_calls": [{"name": "send_email", "arguments": {"to": "a@example.com"}}]}
    first = build(tmp_path / str(completed), [send])
    first.run("send one email", interrupt_during="send_email")
    assert first.sent == []
    manager = CheckpointManager(tmp_path / str(completed) / "cps")
    checkpoint = first.checkpoint(manager)
    assert checkpoint.pending_operation["name"] == "send_email"
    assert checkpoint.turns_completed == 0

    second = build(tmp_path / str(completed), [], sandbox=first.sandbox)
    second.model = SettleBeforeSecondCall([send, send, {"text": "sent"}], completed)
    second.model.harness = second
    result = second.resume(manager.load(checkpoint.checkpoint_id))

    # Turn 1 is refused: nobody knows whether the interrupted attempt landed.
    refused, retried = [c for c in result.tool_calls if not c.extra.get("prior_session")][:2]
    assert refused.extra.get("refused") is True and "TOOL REFUSED" in refused.rendered
    assert second.model.settled_at is True
    resolved = second.events.events("pending_resolved")[0].data
    assert resolved["name"] == "send_email" and resolved["completed"] is completed
    if completed:
        # It did land: the retry is the same side effect again, so it is skipped.
        assert retried.extra.get("suppressed") is True
    else:
        # It never happened: the retry runs.
        assert retried.ok and retried.extra == {}
    # Each harness has its own mailbox; together they are what was delivered.
    assert first.sent + second.sent == expected_mail
    assert result.outcome == "agent_reported_completion"


def test_resolving_when_nothing_is_pending_is_a_no_op(tmp_path):
    harness = build(tmp_path, [{"text": "done"}])
    assert harness.resolve_pending_operation(completed=False) is False
    assert harness.events.events("pending_resolved") == []


def test_interrupted_idempotent_call_is_simply_retried(tmp_path):
    read = {"tool_calls": [{"name": "read_file", "arguments": {"path": "notes.txt"}}]}
    first = build(tmp_path, [read])
    first.sandbox.write_file("notes.txt", "hello")
    first.run("read notes", interrupt_during="read_file")
    manager = CheckpointManager(tmp_path / "cps")
    checkpoint = first.checkpoint(manager)
    assert checkpoint.pending_operation["idempotent"] is True

    second = build(tmp_path, [read, {"text": "read it"}], sandbox=first.sandbox)
    result = second.resume(manager.load(checkpoint.checkpoint_id))
    assert result.tool_calls[-1].ok and result.tool_calls[-1].name == "read_file"
    assert second.events.events("retry_refused") == []


def test_checkpoint_refuses_a_task_with_custom_criteria(tmp_path):
    harness = build(tmp_path, [{"text": "done"}])
    harness.run(TaskSpec(task_id="t", prompt="p", criteria=[Criterion("custom", lambda a: True)]))
    with pytest.raises(ValueError, match="cannot be serialized"):
        harness.checkpoint(CheckpointManager(tmp_path / "cps"))


def test_checkpoint_before_any_run_is_an_error(tmp_path):
    harness = build(tmp_path, [])
    with pytest.raises(RuntimeError, match="run a task first"):
        harness.checkpoint(CheckpointManager(tmp_path / "cps"))


def test_legacy_checkpoint_resumes_as_an_unverified_prompt(tmp_path):
    from harness.state import SessionState

    first = build(tmp_path, SESSION_ONE + SESSION_TWO)
    first.run("two-step task", interrupt_after=1)
    manager = CheckpointManager(tmp_path / "cps")
    legacy = manager.capture(task_id="two-step", sequence=1, context=first.context,
                             session=SessionState(task_id="two-step"), note="legacy")
    manager.save(legacy)

    second = build(tmp_path, SESSION_TWO, sandbox=first.sandbox)
    result = second.resume(manager.load("two-step-cp001"))
    assert result.final_answer == "both files written"
    assert result.outcome == "agent_reported_completion" and result.verification is None
    assert second.events.events("resumed")[0].data["criteria_restored"] is False


def test_two_checkpoints_of_one_run_are_listed_in_order(tmp_path):
    harness = build(tmp_path, SESSION_ONE + SESSION_TWO)
    harness.run(two_step_spec(), interrupt_after=1)
    manager = CheckpointManager(tmp_path / "cps")
    first = harness.checkpoint(manager, sequence=1)
    harness.run(two_step_spec(), interrupt_after=2)
    second = harness.checkpoint(manager, sequence=2)
    assert [item.checkpoint_id for item in manager.list()] == [first.checkpoint_id,
                                                                second.checkpoint_id]
    assert manager.load(second.checkpoint_id).turns_completed == 2
