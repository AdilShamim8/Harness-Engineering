"""Tests for task specs: serializable criteria and the spec round trip."""

import pytest

from harness.spec import (
    Criterion,
    TaskSpec,
    answer_contains,
    criterion_from_dict,
    file_contains,
    file_exists,
    tool_called,
    tool_succeeded,
)

ARTIFACTS = {
    "tool_calls": [
        {"name": "read_file", "ok": True},
        {"name": "delete_file", "ok": False},
        {"name": "write_file", "ok": True},
    ],
    "files": {"notes/a.txt": {"content": "hello harness"}},
    "final_answer": "The task is complete.",
}


def test_spec_round_trip_preserves_every_field():
    spec = TaskSpec(
        task_id="write-note",
        prompt="Write notes/a.txt",
        criteria=[file_exists("notes/a.txt"), file_contains("notes/a.txt", "harness"),
                  tool_called("write_file"), tool_succeeded("read_file"), answer_contains("complete")],
        max_turns=7,
        context_notes="keep it short",
        untrusted_inputs=["page text"],
    )
    restored = TaskSpec.from_dict(spec.to_dict())
    assert restored.task_id == spec.task_id
    assert restored.prompt == spec.prompt
    assert restored.max_turns == 7
    assert restored.context_notes == "keep it short"
    assert restored.untrusted_inputs == ["page text"]
    assert restored.accepted == spec.accepted
    assert all(criterion.evaluate(ARTIFACTS).passed for criterion in restored.criteria)


def test_restored_criteria_still_verify():
    spec = TaskSpec.from_dict(
        TaskSpec(task_id="t", prompt="p", criteria=[file_exists("missing.txt")]).to_dict()
    )
    assert [result.passed for result in spec.passes(ARTIFACTS)] == [False]


def test_custom_callable_cannot_be_serialized():
    spec = TaskSpec(task_id="t", prompt="p", criteria=[Criterion("custom", lambda a: True)])
    with pytest.raises(ValueError, match="cannot be serialized"):
        spec.to_dict()


def test_unknown_criterion_kind_is_rejected():
    with pytest.raises(ValueError, match="unknown criterion kind"):
        criterion_from_dict({"kind": "telepathy", "params": {}})


def test_tool_succeeded_is_stricter_than_tool_called():
    assert tool_called("delete_file").evaluate(ARTIFACTS).passed
    assert not tool_succeeded("delete_file").evaluate(ARTIFACTS).passed
    assert tool_succeeded("write_file").evaluate(ARTIFACTS).passed
    assert not tool_succeeded("send_email").evaluate(ARTIFACTS).passed


def test_file_contains_requires_the_text():
    assert file_contains("notes/a.txt", "harness").evaluate(ARTIFACTS).passed
    assert not file_contains("notes/a.txt", "goodbye").evaluate(ARTIFACTS).passed
    assert not file_contains("other.txt", "hello").evaluate(ARTIFACTS).passed


def test_criterion_names_are_stable_for_reports():
    assert file_exists("a.txt").name == "file exists: a.txt"
    assert tool_called("read_file").name == "tool called: read_file"
    assert tool_succeeded("read_file").name == "tool succeeded: read_file"
    assert answer_contains("done").name == "answer contains 'done'"
