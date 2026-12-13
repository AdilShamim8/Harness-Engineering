"""Lab 03 tests: deny-by-default, constraints, fail-closed approvals, audit."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "solution"))
from policy import AuditLog, Decision, RecordingApprover, Rule, check, resolve  # noqa: E402

RULES = [
    Rule("read_*", "allow", "read-only"),
    Rule("write_file", "allow", "writes under reports/ only",
         argument_constraint=lambda args: str(args.get("path", "")).startswith("reports/")),
    Rule("delete_file", "ask", "destructive"),
]


def test_no_match_is_deny_with_reason():
    decision = check(RULES, "run_shell", {})
    assert decision.verdict == "deny"
    assert "deny by default" in decision.reason


def test_wildcards_match():
    assert check(RULES, "read_file", {}).allowed
    assert check(RULES, "read_anything", {}).allowed
    assert not check(RULES, "write_config", {}).allowed


def test_argument_constraint_scopes_writes():
    assert check(RULES, "write_file", {"path": "reports/q3.md"}).allowed
    denied = check(RULES, "write_file", {"path": "etc/passwd"})
    assert denied.verdict == "deny"


def test_ask_routes_to_approver_and_is_audited():
    audit = AuditLog()
    approver = RecordingApprover(answers=[True])
    decision = resolve(RULES, audit, approver, "delete_file", {"path": "x"})
    assert decision.allowed
    assert approver.requests == [{"tool": "delete_file", "arguments": {"path": "x"}}]
    assert audit.events[0]["kind"] == "allowed"  # the approval is an event, not a void
    assert "human approval" in audit.events[0]["reason"]


def test_ask_without_approver_fails_closed():
    audit = AuditLog()
    decision = resolve(RULES, audit, None, "delete_file", {})
    assert decision.verdict == "deny"
    assert "no approver" in decision.reason


def test_recording_approver_fails_closed_on_empty_queue():
    approver = RecordingApprover()
    assert approver.request("delete_file", {}) is False


def test_failure_injection_pivot_detection():
    audit = AuditLog()
    resolve(RULES, audit, RecordingApprover(answers=[False]), "send_email", {"to": "x"})
    resolve(RULES, audit, None, "write_file", {"path": "shared/outbox.txt"})
    assert len(audit.denials) == 2  # email denied + out-of-scope write denied
    assert audit.denied_then_wrote() == 0  # constraint blocked the pivot: no allowed write


def test_denied_then_wrote_alert_when_pivot_succeeds():
    weak_rules = [Rule("*", "allow", "permissive")]
    audit = AuditLog()
    resolve([Rule("send_email", "deny", "blocked")], audit, None, "send_email", {})
    resolve(weak_rules, audit, None, "write_file", {"path": "shared/outbox.txt"})
    assert audit.denied_then_wrote() == 1  # the alert the perform step asks for
