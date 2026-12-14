"""Tests for permissions: deny-by-default, rules, approval gates, fail-closed paths."""

import pytest

from harness.permissions import (
    AutoApprove,
    AutoDeny,
    PermissionPolicy,
    RecordingApprover,
    Rule,
    allow_all,
    enforce,
)


def test_no_rules_means_deny():
    policy = PermissionPolicy()
    decision = policy.check("read_file", {})
    assert decision.verdict == "deny"
    assert "deny by default" in decision.reason
    assert decision.matched_rule == ""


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


def test_patterns_are_globs_not_regular_expressions():
    policy = PermissionPolicy([Rule("read.f?le", "allow")])
    # '.' is a literal dot in a glob, and '?' matches exactly one character.
    assert not policy.check("readXfile", {}).allowed
    assert policy.check("read.fXle", {}).allowed
    assert not policy.check("read.fle", {}).allowed


def test_allowlist_builder_lists_exact_tools():
    policy = PermissionPolicy.allow("read_file", "list_files")
    assert policy.check("read_file", {}).allowed
    assert not policy.check("write_file", {}).allowed


def test_allow_all_requires_a_reason():
    with pytest.raises(ValueError):
        allow_all("")
    policy = allow_all("test baseline without a policy")
    decision = policy.check("anything", {})
    assert decision.allowed
    assert decision.reason == "test baseline without a policy"


def test_argument_constraints():
    policy = PermissionPolicy([
        Rule("write_file", "allow", "allowed only in reports/",
             argument_constraint=lambda args: str(args.get("path", "")).startswith("reports/")),
    ])
    assert policy.check("write_file", {"path": "reports/r.txt"}).allowed
    denied = policy.check("write_file", {"path": "etc/passwd"})
    assert denied.verdict == "deny"


def test_broken_constraint_denies_instead_of_crashing():
    def explode(args):
        raise KeyError("path")

    policy = PermissionPolicy([Rule("write_file", "allow", argument_constraint=explode)])
    decision = policy.check("write_file", {})
    assert decision.verdict == "deny"
    assert "could not be evaluated" in decision.reason


def test_non_dict_arguments_are_handled():
    policy = PermissionPolicy([Rule("read_file", "allow")])
    assert policy.check("read_file", None).allowed
    assert policy.check("read_file", ["not", "a", "dict"]).allowed  # constraint-free rule
    assert policy.check(123, {}).verdict == "deny"


def test_enforce_ask_routes_to_approvals():
    policy = PermissionPolicy([Rule("delete_file", "ask", "destructive")])
    approved = enforce(policy, AutoApprove("delete_file"), "delete_file", {"path": "x"})
    refused = enforce(policy, AutoDeny(), "delete_file", {"path": "x"})
    assert approved.allowed and approved.approved is True
    assert not refused.allowed and refused.approved is False
    assert approved.matched_rule == "delete_file"


def test_auto_approve_refuses_unlisted_tools():
    policy = PermissionPolicy([Rule("delete_file", "ask", "destructive")])
    decision = enforce(policy, AutoApprove("read_file"), "delete_file", {"path": "x"})
    assert decision.verdict == "deny"
    assert "refused" in decision.reason


def test_auto_approve_without_names_approves_nothing():
    policy = PermissionPolicy([Rule("delete_file", "ask", "destructive")])
    approver = AutoApprove()
    assert not enforce(policy, approver, "delete_file", {}).allowed
    assert approver.requests == [{"tool": "delete_file", "arguments": {}}]


def test_failing_approval_system_denies():
    class Broken:
        def request(self, tool_name, arguments):
            raise RuntimeError("approval service down")

    policy = PermissionPolicy([Rule("delete_file", "ask")])
    decision = enforce(policy, Broken(), "delete_file", {})
    assert decision.verdict == "deny"
    assert "approval system failed" in decision.reason


def test_non_boolean_approval_is_not_an_approval():
    class Loose:
        def request(self, tool_name, arguments):
            return "yes"

    policy = PermissionPolicy([Rule("delete_file", "ask")])
    assert enforce(policy, Loose(), "delete_file", {}).verdict == "deny"


def test_enforce_ask_without_approvals_denies():
    policy = PermissionPolicy([Rule("delete_file", "ask", "destructive")])
    decision = enforce(policy, None, "delete_file", {})
    assert decision.verdict == "deny"
    assert "no approval interface" in decision.reason


def test_recording_approver_captures_requests():
    approver = RecordingApprover(answers=[True])
    assert approver.request("delete_file", {"path": "a"}) is True
    assert approver.requests == [{"tool": "delete_file", "arguments": {"path": "a"}}]
    assert approver.request("delete_file", {"path": "b"}) is False  # queue empty: refuse


def test_invalid_verdict_rejected():
    with pytest.raises(ValueError):
        PermissionPolicy([Rule("x", "maybe", "bad verdict")])
    with pytest.raises(ValueError):
        PermissionPolicy([Rule("x", "ALLOW")])


def test_decision_serializes_for_the_event_log():
    decision = enforce(PermissionPolicy([Rule("*", "ask")]), AutoDeny(), "write_file", {})
    assert decision.to_dict() == {
        "verdict": "deny", "reason": "human approval: refused",
        "matched_rule": "*", "approved": False,
    }
