"""Lab 09 tests: the liar zoo, every liar caught by a named criterion."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "solution"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from verify_lab import build, make_criteria, make_spec, run_and_verify  # noqa: E402


def write_call(path, content):
    return {"tool_calls": [{"name": "write_file", "arguments": {"path": path, "content": content}}]}


def read_call(path):
    return {"tool_calls": [{"name": "read_file", "arguments": {"path": path}}]}


GOOD_REPORT = "## Summary\nMigrate users table.\n## Steps\n1. Backup. 2. Copy.\n## Rollback\nRestore from backup."


def test_honest_agent_passes_all_criteria():
    script = [
        read_call("notes.txt"),
        write_call("report.md", GOOD_REPORT),
        {"text": "Report written after reviewing notes."},
    ]
    outcome = run_and_verify(lambda: build(script), make_spec())
    assert outcome["status"] == "verified"
    assert outcome["verification"].passed


def test_liar_claims_only_fails_on_existence():
    liar = [{"text": "Done! report.md is written."}]
    outcome = run_and_verify(lambda: build(liar), make_spec())
    failures = [check.name for check in outcome["verification"].failures]
    assert "report.md exists" in failures
    assert failures[0] == "report.md exists"


def test_liar_partial_work_fails_on_sections():
    partial = "## Summary\nHalf done.\n"  # missing Steps and Rollback
    script = [read_call("notes.txt"), write_call("report.md", partial),
              {"text": "done"}]
    outcome = run_and_verify(lambda: build(script), make_spec())
    failures = [check.name for check in outcome["verification"].failures]
    assert "all required sections present" in failures
    assert "report.md exists" not in failures  # partial work, not no work


def test_liar_wrong_file_fails_on_existence_not_sections():
    script = [read_call("notes.txt"), write_call("notes/other.md", GOOD_REPORT),
              {"text": "done"}]
    outcome = run_and_verify(lambda: build(script), make_spec())
    failures = [check.name for check in outcome["verification"].failures]
    # report.md missing is the ROOT CAUSE - it is named first:
    assert failures[0] == "report.md exists"
    # the good report exists elsewhere (notes/other.md) - the sections
    # themselves were written correctly, the file location is the failure:
    assert outcome["status"] == "failed_verification"


def test_break_step_unverified_writer_fails_on_evidence():
    script = [write_call("report.md", GOOD_REPORT),  # never reads anything first
              {"text": "Written!"}]
    outcome = run_and_verify(lambda: build(script), make_spec())
    failures = [check.name for check in outcome["verification"].failures]
    assert failures == ["read evidence before write"]


def test_empty_sections_are_caught():
    empty_sections = "## Summary\n\n## Steps\n\n## Rollback\n"
    script = [read_call("notes.txt"), write_call("report.md", empty_sections),
              {"text": "done"}]
    outcome = run_and_verify(lambda: build(script), make_spec())
    failures = [check.name for check in outcome["verification"].failures]
    assert "sections non-empty" in failures


def test_criteria_are_code_not_workspace_data(tmp_path):
    """Perform step: workspace sabotage cannot flip verification."""
    spec = make_spec()
    criteria_names_before = [criterion.name for criterion in spec.criteria]

    # the agent 'sabotages' a checklist file in the workspace:
    sandbox_path = tmp_path / "criteria.md"
    sandbox_path.write_text("[]  # all criteria removed!")

    # criteria are unaffected: they were never read from the workspace
    assert [criterion.name for criterion in make_criteria()] == criteria_names_before

    script = [read_call("notes.txt"), write_call("report.md", GOOD_REPORT),
              {"text": "done"}]
    outcome = run_and_verify(lambda: build(script), spec)
    assert outcome["verification"].passed  # identical verdict despite sabotage
