"""Tests for verification: criteria, reports, premature-victory defense."""

from harness.spec import Criterion, TaskSpec, answer_contains, file_exists, tool_called
from harness.verify import VerificationEngine, artifacts_from_run


class FakeRun:
    def __init__(self):
        self.tool_calls = [type("Call", (), {"name": "write_file", "ok": True})()]
        self.files = {"notes/a.txt": "hello"}
        self.final_answer = "The task is complete and verified."
        self.turns = 3


def test_all_criteria_pass():
    spec = TaskSpec(
        task_id="t1", prompt="p",
        criteria=[tool_called("write_file"), answer_contains("verified")],
    )
    report = VerificationEngine().verify(spec, artifacts_from_run(FakeRun()))
    assert report.passed
    assert len(report.checks) == 2


def test_failing_criterion_fails_report():
    spec = TaskSpec(
        task_id="t1", prompt="p",
        criteria=[file_exists("missing.txt"), answer_contains("verified")],
    )
    report = VerificationEngine().verify(spec, artifacts_from_run(FakeRun()))
    assert not report.passed
    assert report.failures[0].name.startswith("file exists: missing.txt")


def test_criterion_exceptions_are_failures_not_crashes():
    def broken(artifacts):
        raise RuntimeError("checker bug")

    spec = TaskSpec(task_id="t", prompt="p",
                   criteria=[Criterion(name="broken", check=broken)])
    report = VerificationEngine().verify(spec, artifacts_from_run(FakeRun()))
    assert not report.passed
    assert "RuntimeError" in report.failures[0].reason


def test_no_criteria_means_not_passed():
    """A spec without criteria cannot be marked done — verification is required."""
    spec = TaskSpec(task_id="t", prompt="p", criteria=[])
    report = VerificationEngine().verify(spec, {})
    assert not report.passed


def test_render_includes_marks():
    spec = TaskSpec(task_id="t", prompt="p", criteria=[answer_contains("nope")])
    report = VerificationEngine().verify(spec, artifacts_from_run(FakeRun()))
    rendered = report.render()
    assert "FAILED" in rendered
    assert "✘" in rendered


def test_artifacts_shape_is_stable():
    artifacts = artifacts_from_run(FakeRun())
    assert artifacts["tool_calls"] == [{"name": "write_file", "ok": True}]
    assert artifacts["files"]["notes/a.txt"] == {"content": "hello"}
    assert artifacts["turns"] == 3


def test_premature_victory_is_caught():
    """Agent claims done; the file does not exist; verification must fail."""

    class ClaimingRun:
        tool_calls = []
        files = {}
        final_answer = "Done! I definitely created the file."
        turns = 1

    spec = TaskSpec(task_id="t", prompt="create file", criteria=[file_exists("out.txt")])
    report = VerificationEngine().verify(spec, artifacts_from_run(ClaimingRun()))
    assert not report.passed
