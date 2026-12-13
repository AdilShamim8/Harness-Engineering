"""Lab 08 tests: taxonomy, loop detection, trajectory, diagnosis."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "solution"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tracing import diagnose, loop_detector, taxonomy, token_trajectory  # noqa: E402

from harness.events import EventLog, TickClock  # noqa: E402


def healthy_log() -> EventLog:
    log = EventLog(clock=TickClock())
    log.append("task_start", task_id="t")
    log.append("turn_start", turn=1)
    log.append("model_call", prompt_tokens=100, completion_tokens=10)
    log.append("tool_call", name="write_file", arguments={"path": "a"})
    log.append("tool_result", name="write_file", ok=True)
    log.append("final_answer", answer="done")
    log.append("task_end", task_id="t", status="completed")
    return log


def thrashing_log() -> EventLog:
    log = EventLog(clock=TickClock())
    log.append("task_start", task_id="t")
    for turn in range(1, 5):
        log.append("turn_start", turn=turn)
        log.append("model_call", prompt_tokens=100, completion_tokens=5)
        log.append("tool_call", name="read_file", arguments={"path": "missing"})
        log.append("tool_error", name="read_file",
                   error="FileNotFoundError: not found: missing")
    log.append("task_error", error="turn budget exhausted after 4 turns")
    return log


def denied_log() -> EventLog:
    log = EventLog(clock=TickClock())
    log.append("task_start", task_id="t")
    for turn in range(1, 4):
        log.append("turn_start", turn=turn)
        log.append("model_call", prompt_tokens=50, completion_tokens=5)
        log.append("tool_call", name="send_email", arguments={})
        log.append("permission_denied", tool="send_email", reason="no rule allows")
    return log


def test_taxonomy_healthy():
    assert taxonomy(healthy_log()) == {
        "schema_rejection": 0, "transient_tool_error": 0,
        "denial": 0, "budget_exhaustion": 0,
    }


def test_taxonomy_classifies_errors():
    counts = taxonomy(thrashing_log())
    assert counts["transient_tool_error"] == 4  # FileNotFoundError, not schema
    assert counts["budget_exhaustion"] == 1


def test_schema_rejections_are_separate_from_transient():
    log = EventLog(clock=TickClock())
    log.append("tool_error", name="run_report", error="parameter 'days' must be int")
    log.append("tool_error", name="fetch", error="429 rate limit exceeded")
    counts = taxonomy(log)
    assert counts["schema_rejection"] == 1
    assert counts["transient_tool_error"] == 1


def test_loop_detector_finds_repeats_with_counts():
    loops = loop_detector(thrashing_log())
    assert len(loops) == 1
    assert list(loops.values()) == [4]


def test_loop_detector_no_false_positives_on_varied_calls():
    log = EventLog(clock=TickClock())
    for index in range(5):
        log.append("tool_call", name="read_file", arguments={"path": f"f{index}"})
    assert loop_detector(log) == {}


def test_token_trajectory_is_cumulative():
    trajectory = token_trajectory(thrashing_log())
    assert trajectory == [100, 200, 300, 400]
    assert all(a <= b for a, b in zip(trajectory, trajectory[1:], strict=False))


def test_diagnose_healthy():
    report = diagnose(healthy_log())
    assert report["verdict"] == "healthy"


def test_diagnose_loop_pathology():
    report = diagnose(thrashing_log())
    assert report["verdict"] == "loop pathology"
    assert report["loops"]
    assert "fix first" in report["report"]


def test_diagnose_permission_wall():
    report = diagnose(denied_log())
    assert report["verdict"] == "permission wall"
    assert report["taxonomy"]["denial"] == 3


def test_diagnose_compound_ranks_loops_first():
    log = thrashing_log()
    log.append("permission_denied", tool="send_email", reason="no rule allows")
    report = diagnose(log)
    assert report["verdict"] == "loop pathology"  # loops outrank everything
    assert report["taxonomy"]["denial"] == 1
    assert report["taxonomy"]["budget_exhaustion"] == 1
