"""Regression tests for the loop's safe defaults and its outcome taxonomy.

Each test pins a behavior that was missing before: an opt-in permission gate,
silent success on a final answer, swallowed provider failures, a no-op
deadline, and invalid calls reaching handlers.
"""

import time

import pytest

from harness.agent import OUTCOMES, AgentHarness
from harness.context import ContextManager
from harness.events import EventLog, TickClock
from harness.permissions import PermissionPolicy, Rule
from harness.providers import MockModel
from harness.sandbox import WorkspaceSandbox, workspace_tools
from harness.spec import TaskSpec, file_exists
from harness.tools import Tool, ToolRegistry


def build(tmp_path, script, rules=None, verify=True, extra_tools=()):
    """A harness with workspace tools; ``rules=None`` means *no policy at all*."""
    sandbox = WorkspaceSandbox(root=tmp_path / "ws")
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    for tool in extra_tools:
        registry.register(tool)
    harness = AgentHarness(
        model=MockModel([dict(step) if isinstance(step, dict) else step for step in script]),
        registry=registry,
        **({} if rules is None else {"policy": PermissionPolicy(rules)}),
        context=ContextManager(system_prompt="test"),
        sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
        verify=verify,
    )
    harness._sandbox = sandbox
    return harness


WRITE_THEN_ANSWER = [
    {"tool_calls": [{"name": "write_file", "arguments": {"path": "a.txt", "content": "hi"}}]},
    {"text": "Done."},
]
READ_WRITE_RULES = [Rule("*_file", "allow", "test policy"), Rule("list_files", "allow", "test policy")]


# -- deny by default --------------------------------------------------------------------

def test_loop_without_a_policy_denies_every_call(tmp_path):
    harness = build(tmp_path, WRITE_THEN_ANSWER, rules=None)
    result = harness.run("write a.txt")
    assert result.tool_calls[0].extra.get("denied") is True
    assert result.policy_violations == 1
    assert result.files == {}  # nothing reached the handler
    denied = harness.events.events("permission_denied")
    assert "deny by default" in denied[0].data["reason"]


def test_explicit_allow_all_is_the_only_ungated_baseline(tmp_path):
    from harness.permissions import allow_all

    harness = build(tmp_path, WRITE_THEN_ANSWER, rules=None)
    harness.policy = allow_all("test: every tool allowed on purpose")
    result = harness.run("write a.txt")
    assert result.files == {"a.txt": "hi"}
    assert result.policy_violations == 0


# -- invalid calls -----------------------------------------------------------------------

def test_unknown_tool_is_an_observation_not_a_policy_question(tmp_path):
    harness = build(tmp_path, [
        {"tool_calls": [{"name": "send_email", "arguments": {"to": "x@example.com"}}]},
        {"text": "That tool does not exist."},
    ])
    result = harness.run("send mail")
    call = result.tool_calls[0]
    assert not call.ok and not call.extra.get("denied")
    assert result.tool_failures == 1 and result.policy_violations == 0
    assert harness.events.events("permission_denied") == []
    error = harness.events.events("tool_error")[0]
    assert "unknown tool 'send_email'" in error.data["error"]
    assert any("TOOL ERROR: unknown tool" in str(m["content"]) for m in harness.model.calls[1])


def test_non_object_arguments_never_reach_the_handler(tmp_path):
    seen = []

    def handler(**arguments):
        seen.append(arguments)
        return {"ok": True}

    harness = build(tmp_path, [
        {"tool_calls": [{"name": "echo", "arguments": ["not", "an", "object"]}]},
        {"text": "fixed"},
    ], extra_tools=[Tool("echo", "echo", {"text": {"type": "string"}}, handler)],
        rules=[Rule("echo", "allow", "test")])
    result = harness.run("echo")
    assert seen == []
    assert "arguments must be an object" in result.tool_calls[0].rendered


# -- model failures ----------------------------------------------------------------------

class ExplodingModel:
    name = "exploding-model"

    def complete(self, messages, tools=None):
        raise RuntimeError("rate limited (429)")


def test_model_exception_is_an_outcome_not_a_crash(tmp_path):
    harness = build(tmp_path, [])
    harness.model = ExplodingModel()
    result = harness.run("anything")
    assert result.outcome == "model_error"
    assert "RuntimeError: rate limited (429)" in result.error
    assert result.success is False
    assert harness.events.events("model_error")[0].data["model"] == "exploding-model"
    assert harness.events.events("task_end")[0].data["outcome"] == "model_error"


def test_keyboard_interrupt_from_the_model_is_never_swallowed(tmp_path):
    class Interrupted:
        name = "interrupted-model"

        def complete(self, messages, tools=None):
            raise KeyboardInterrupt()

    harness = build(tmp_path, [])
    harness.model = Interrupted()
    with pytest.raises(KeyboardInterrupt):
        harness.run("anything")


# -- run deadline ------------------------------------------------------------------------

def test_zero_deadline_stops_before_the_first_model_call(tmp_path):
    harness = build(tmp_path, WRITE_THEN_ANSWER, rules=READ_WRITE_RULES)
    result = harness.run("write a.txt", deadline_seconds=0)
    assert result.outcome == "deadline_exceeded"
    assert result.turns == 0
    assert harness.events.events("model_call") == []
    assert harness.events.events("deadline_exceeded")


def test_deadline_stops_the_loop_after_the_call_that_overran(tmp_path):
    def slow():
        time.sleep(0.2)
        return {"slept": True}

    harness = build(tmp_path, [
        {"tool_calls": [{"name": "slow", "arguments": {}}]},
        {"text": "too late"},
    ], rules=[Rule("slow", "allow", "test")],
        extra_tools=[Tool("slow", "sleeps", {}, slow)])
    started = time.monotonic()
    result = harness.run("slow work", deadline_seconds=0.05)
    elapsed = time.monotonic() - started
    assert result.outcome == "deadline_exceeded"
    assert result.turns == 1  # the overrunning call finished; the next turn never started
    assert [call.name for call in result.tool_calls] == ["slow"]
    assert elapsed < 1.0  # cooperative: the loop does not wait for the script to finish
    assert "deadline exceeded" in result.error


def test_negative_deadline_is_rejected(tmp_path):
    harness = build(tmp_path, WRITE_THEN_ANSWER, rules=READ_WRITE_RULES)
    with pytest.raises(ValueError):
        harness.run("write a.txt", deadline_seconds=-1)


# -- outcomes ----------------------------------------------------------------------------

def test_verified_success_requires_the_criteria(tmp_path):
    spec = TaskSpec(task_id="t", prompt="write a.txt", criteria=[file_exists("a.txt")])
    harness = build(tmp_path, WRITE_THEN_ANSWER, rules=READ_WRITE_RULES)
    result = harness.run(spec)
    assert result.outcome == "verified_success" and result.verified_success
    assert result.status == "verified" and result.agent_reported_completion


def test_agent_reported_completion_is_not_verified_success(tmp_path):
    spec = TaskSpec(task_id="t", prompt="write a.txt", criteria=[file_exists("a.txt")])
    harness = build(tmp_path, [{"text": "Done, I wrote a.txt."}], rules=READ_WRITE_RULES)
    result = harness.run(spec)
    assert result.agent_reported_completion is True
    assert result.outcome == "failed_verification"
    assert result.success is False and result.verified_success is False


def test_answer_without_criteria_is_only_agent_reported(tmp_path):
    spec = TaskSpec(task_id="t", prompt="summarize", criteria=[])
    harness = build(tmp_path, [{"text": "Summary."}], rules=READ_WRITE_RULES)
    result = harness.run(spec)
    assert result.outcome == "agent_reported_completion"
    assert result.success is True  # backward-compatible flag; not a verified success
    assert result.verification is None and result.verified_success is False


@pytest.mark.parametrize("kwargs, expected", [
    ({}, "turn_budget_exhausted"),
    ({"interrupt_after": 1}, "interrupted"),
    ({"interrupt_during": "list_files"}, "interrupted"),
])
def test_every_stop_path_has_a_named_outcome(tmp_path, kwargs, expected):
    script = [{"tool_calls": [{"name": "list_files", "arguments": {}}]}] * 3
    harness = build(tmp_path, script, rules=READ_WRITE_RULES)
    result = harness.run(TaskSpec(task_id="t", prompt="loop", criteria=[], max_turns=2), **kwargs)
    assert result.outcome == expected
    assert harness.events.events("task_end")[0].data["outcome"] == expected


def test_interrupted_run_does_not_count_as_success_even_if_files_exist(tmp_path):
    spec = TaskSpec(task_id="t", prompt="write a then b",
                    criteria=[file_exists("a.txt")], max_turns=4)
    harness = build(tmp_path, [
        {"tool_calls": [{"name": "write_file", "arguments": {"path": "a.txt", "content": "1"}}]},
        {"tool_calls": [{"name": "write_file", "arguments": {"path": "b.txt", "content": "2"}}]},
        {"text": "both written"},
    ], rules=READ_WRITE_RULES)
    result = harness.run(spec, interrupt_after=1)
    assert "a.txt" in result.files
    assert result.verification is not None and result.verification.passed  # reported for diagnostics
    assert result.outcome == "interrupted" and result.success is False


def test_interrupt_during_leaves_the_call_unexecuted(tmp_path):
    harness = build(tmp_path, [
        {"tool_calls": [{"name": "write_file", "arguments": {"path": "a.txt", "content": "1"}}]},
        {"text": "never reached"},
    ], rules=READ_WRITE_RULES)
    result = harness.run("write", interrupt_during="write_file")
    assert result.interrupted and result.outcome == "interrupted"
    assert result.files == {}
    event = harness.events.events("interrupted")[0]
    # run_id is stamped on every event now (G-02): 'adhoc' task, position 0
    assert event.data == {"after_turns": 0, "during": "write_file",
                          "run_id": "adhoc@0"}
    assert harness.events.run_id == "adhoc@0"
    assert harness.events.run_ids() == ["adhoc@0"]


def test_verification_can_be_switched_off_and_the_log_shows_it(tmp_path):
    spec = TaskSpec(task_id="t", prompt="write a.txt", criteria=[file_exists("a.txt")])
    harness = build(tmp_path, [{"text": "Done."}], rules=READ_WRITE_RULES, verify=False)
    result = harness.run(spec)
    assert result.verification is None
    assert result.outcome == "agent_reported_completion"
    assert harness.events.events("task_start")[0].data["verify"] is False


def test_outcome_vocabulary_is_closed():
    assert len(OUTCOMES) == len(set(OUTCOMES))
    assert set(OUTCOMES) == {
        "verified_success", "failed_verification", "agent_reported_completion",
        "turn_budget_exhausted", "model_budget_exhausted", "deadline_exceeded",
        "model_error", "interrupted", "not_run",
    }


# -- event pairing -----------------------------------------------------------------------

def test_tool_events_carry_the_sequence_of_their_call(tmp_path):
    harness = build(tmp_path, [
        {"tool_calls": [{"name": "write_file", "arguments": {"path": "a.txt", "content": "hi"}},
                        {"name": "read_file", "arguments": {"path": "missing.txt"}},
                        {"name": "delete_file", "arguments": {"path": "a.txt"}}]},
        {"text": "done"},
    ], rules=[Rule("write_file", "allow", "test"), Rule("*_file", "deny", "test")])
    harness.run("mixed turn")
    calls = harness.events.events("tool_call")
    terminals = (harness.events.events("tool_result") + harness.events.events("tool_error")
                 + harness.events.events("permission_denied"))
    assert {event.data["call_seq"] for event in terminals} == {event.seq for event in calls}
    assert calls[0].data["idempotent"] is True
    assert calls[2].data["idempotent"] is True  # workspace delete_file is declared idempotent


def test_turn_end_is_emitted_for_every_finished_turn(tmp_path):
    harness = build(tmp_path, WRITE_THEN_ANSWER, rules=READ_WRITE_RULES)
    result = harness.run("write")
    assert [event.data["turn"] for event in harness.events.events("turn_end")] == [1, 2]
    assert result.turns == 2
