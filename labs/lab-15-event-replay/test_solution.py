"""Lab 15 tests: replay, diff, determinism assertion, regression guard."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "solution"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from replay_lab import assert_identical, diff, failure_signature, regression_guard, render  # noqa: E402

from harness.events import EventLog, TickClock  # noqa: E402
import pytest  # noqa: E402


def healthy_log() -> EventLog:
    log = EventLog(clock=TickClock())
    log.append("task_start", task_id="t")
    log.append("turn_start", turn=1)
    log.append("tool_call", name="read_file", arguments={"path": "a"})
    log.append("tool_result", name="read_file", ok=True)
    log.append("final_answer", answer="done")
    return log


def thrashing_log() -> EventLog:
    log = EventLog(clock=TickClock())
    log.append("task_start", task_id="t")
    for index in range(6):
        log.append("turn_start", turn=index + 1)
        log.append("tool_call", name="read_file", arguments={"path": "missing"})
        log.append("tool_error", name="read_file", error="FileNotFoundError")
    log.append("task_error", error="turn budget exhausted")
    return log


def test_render_lists_every_event_in_order():
    text = render(healthy_log())
    assert text.startswith("replay: 5 events")
    assert "#001 task_start" in text
    assert "#005 final_answer" in text


def test_diff_catches_data_changes():
    one = healthy_log()
    two = healthy_log()
    two.append("extra", x=1)
    assert any("event count differs" in problem for problem in diff(one, two))


def test_identical_logs_pass():
    assert diff(healthy_log(), healthy_log()) == []
    assert_identical(healthy_log(), healthy_log())


def test_diff_catches_reordered_events():
    one = healthy_log()
    two = EventLog(clock=TickClock())
    two.append("task_start", task_id="t")
    two.append("tool_call", name="read_file", arguments={"path": "a"})  # order flipped
    two.append("turn_start", turn=1)
    assert diff(one, two) != []


def test_failure_signature_finds_repeats():
    signature = failure_signature(thrashing_log())
    assert "read_file(('path', 'missing'))" in signature["repeated_calls"]
    assert signature["repeated_calls"]["read_file(('path', 'missing'))"] == 6


def test_regression_guard_catches_reintroduced_failure():
    guard = regression_guard(thrashing_log())
    assert guard(thrashing_log()) is True  # the pathology returned
    assert guard(healthy_log()) is False   # healthy runs pass


def test_fixed_run_passes_the_guard():
    fixed = EventLog(clock=TickClock())
    fixed.append("task_start", task_id="t")
    for index in range(3):  # varied calls: no repeats -> different pathology
        fixed.append("tool_call", name="read_file", arguments={"path": f"f{index}"})
        fixed.append("tool_result", name="read_file", ok=True)
    fixed.append("final_answer", answer="ok")
    assert regression_guard(thrashing_log())(fixed) is False


def test_assert_identical_raises_with_report():
    one = healthy_log()
    two = healthy_log()
    two.append("tool_error", name="x", error="boom")
    with pytest.raises(AssertionError, match="not identical"):
        assert_identical(one, two)
