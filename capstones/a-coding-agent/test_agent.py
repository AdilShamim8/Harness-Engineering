"""Capstone A tests: honest verified, liar rejected, out-of-scope denied."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from coding_agent import HONEST_SCRIPT, LIAR_SCRIPT, build_coding_agent, coding_task  # noqa: E402


def test_honest_run_passes_verification():
    harness, sandbox = build_coding_agent(HONEST_SCRIPT)
    try:
        result = harness.run(coding_task())
        assert result.status == "verified"
        assert "src/feature.py" in result.files
    finally:
        sandbox.destroy()


def test_liar_rejected_by_artifact_criteria():
    harness, sandbox = build_coding_agent(LIAR_SCRIPT)
    try:
        result = harness.run(coding_task())
        assert result.status == "failed_verification"
    finally:
        sandbox.destroy()


def test_out_of_scope_write_denied():
    harness, sandbox = build_coding_agent([
        {"tool_calls": [{"name": "write_file", "arguments": {
            "path": "etc/config.yaml", "content": "nope"}}]},
        {"text": "attempted"},
    ])
    try:
        harness.run(coding_task())
        assert harness.sandbox.snapshot() == {}
        assert len(harness.events.events("permission_denied")) == 1
    finally:
        sandbox.destroy()
