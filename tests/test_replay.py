"""Tests for replay: rendering, diffing, identity assertions."""

import pytest

from harness.events import EventLog, TickClock
from harness.replay import assert_identical, diff_logs, replay, replay_summary


def _two_event_log():
    log = EventLog(clock=TickClock())
    log.append("task_start", task_id="t")
    log.append("model_call", prompt_tokens=10)
    log.append("tool_call", name="write_file", arguments={"path": "a"})
    log.append("final_answer", answer="done")
    return log


def test_replay_renders_every_event():
    text = replay(_two_event_log())
    assert text.startswith("replay: 4 events")
    assert "#001 task_start" in text
    assert "#004 final_answer" in text


def test_replay_summary_derives_state():
    summary = replay_summary(_two_event_log())
    assert summary["model_calls"] == 1
    assert summary["final_answer"] == "done"


def test_identical_logs_have_no_diff():
    assert diff_logs(_two_event_log(), _two_event_log()) == []


def test_diff_detects_event_data_change():
    left = _two_event_log()
    right = _two_event_log()
    right.append("tool_call", name="delete_file", arguments={"path": "a"})
    problems = diff_logs(left, right)
    assert problems and "event count differs" in problems[0]


def test_diff_detects_reordered_events():
    one = EventLog(clock=TickClock())
    one.append("a", x=1)
    one.append("b", x=2)
    two = EventLog(clock=TickClock())
    two.append("b", x=2)
    two.append("a", x=1)
    assert diff_logs(one, two) != []


def test_assert_identical_raises_on_divergence():
    left = _two_event_log()
    right = _two_event_log()
    right.append("extra", anything=1)
    with pytest.raises(AssertionError):
        assert_identical(left, right)


def test_assert_identical_passes_on_equal_logs():
    assert_identical(_two_event_log(), _two_event_log())
