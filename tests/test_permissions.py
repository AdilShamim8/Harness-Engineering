"""Tests for permissions: deny-by-default, rules, approval gates."""

from harness.permissions import (
    AutoApprove,
    AutoDeny,
    PermissionPolicy,
    RecordingApprover,
    Rule,
    enforce,
)


def test_no_rules_means_deny():
    policy = PermissionPolicy()
    decision = policy.check("read_file", {})
    assert decision.verdict == "deny"
    assert "deny by default" in decision.reason


def test_first_matching_rule_wins():
    policy = PermissionPolicy([
        Rule("delete_*", "ask", "destructive"),
        Rule("read_file", "allow", "read-only"),
    ])
    assert policy.check("delete_file", {}).verdict == "ask"
    assert policy.check("read_file", {}).verdict == "allow"


def test_wildcard_patterns():
    policy = PermissionPolicy([Rule("*_file", "allow", "file tools")])
    assert policy.check("read_file", {}).allowed
    assert policy.check("write_file", {}).allowed
    assert not policy.check("run_shell", {}).allowed


def test_argument_constraints():
    policy = PermissionPolicy([
        Rule("write_file", "allow", "allowed only in reports/",
             argument_constraint=lambda args: str(args.get("path", "")).startswith("reports/")),
    ])
    assert policy.check("write_file", {"path": "reports/r.txt"}).allowed
    denied = policy.check("write_file", {"path": "etc/passwd"})
    assert denied.verdict == "deny"


def test_enforce_ask_routes_to_approvals():
    policy = PermissionPolicy([Rule("delete_file", "ask", "destructive")])
    approved = enforce(policy, AutoApprove(), "delete_file", {"path": "x"})
    refused = enforce(policy, AutoDeny(), "delete_file", {"path": "x"})
    assert approved.allowed
    assert not refused.allowed


def test_enforce_ask_without_approvals_denies():
    policy = PermissionPolicy([Rule("delete_file", "ask", "destructive")])
    decision = enforce(policy, None, "delete_file", {})
    assert decision.verdict == "deny"
    assert "no approval interface" in decision.reason


def test_recording_approver_captures_requests():
    approver = RecordingApprover(answers=[True])
    assert approver.request("delete_file", {"path": "a"}) is True
    assert approver.requests == [{"tool": "delete_file", "arguments": {"path": "a"}}]


def test_invalid_verdict_rejected():
    policy = PermissionPolicy([Rule("x", "maybe", "bad verdict")])
    import pytest

    with pytest.raises(ValueError):
        policy.check("x", {})
