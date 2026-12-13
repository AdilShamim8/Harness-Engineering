"""Permissions and approval gates.

Deny by default (ADR-004): a tool call without an explicit allow rule is
refused. Rules can match tool names and constrain arguments. Sensitive
actions route to an :class:`ApprovalInterface` — the human-in-the-loop
control point every production harness needs (Module 08).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

VERDICTS = ("allow", "deny", "ask")


@dataclass
class Decision:
    verdict: str  # allow | deny | ask
    reason: str = ""

    @property
    def allowed(self) -> bool:
        return self.verdict == "allow"


@dataclass
class Rule:
    """One policy rule. ``tool`` is a glob-ish pattern (fnmatch style)."""

    tool: str
    verdict: str  # allow | deny | ask
    reason: str = ""
    argument_constraint: object = None  # callable(dict) -> bool; rule applies only if it passes

    def matches(self, tool_name: str, arguments: dict) -> bool:
        if not re.fullmatch(self.tool.replace("*", ".*"), tool_name):
            return False
        if self.argument_constraint is None:
            return True
        return bool(self.argument_constraint(arguments or {}))


class PermissionError_(RuntimeError):
    """A tool call was denied by policy. Loop-level, not a crash."""


class PermissionPolicy:
    """First matching rule wins; no match = deny."""

    def __init__(self, rules: list[Rule] | None = None) -> None:
        self.rules: list[Rule] = list(rules or [])

    def add(self, rule: Rule) -> PermissionPolicy:
        self.rules.append(rule)
        return self

    def check(self, tool_name: str, arguments: dict | None = None) -> Decision:
        arguments = arguments or {}
        for rule in self.rules:
            if rule.matches(tool_name, arguments):
                if rule.verdict not in VERDICTS:
                    raise ValueError(f"invalid verdict in rule for {rule.tool}: {rule.verdict}")
                return Decision(rule.verdict, rule.reason)
        return Decision("deny", f"no rule allows tool '{tool_name}' (deny by default)")


class ApprovalInterface:
    """Human (or automated) approval for 'ask' verdicts."""

    mode: str = "interface"

    def request(self, tool_name: str, arguments: dict) -> bool:
        raise NotImplementedError


class AutoApprove(ApprovalInterface):
    """Tests and demos: approves everything asked. Never use with risky tools."""

    mode = "auto-approve"

    def request(self, tool_name: str, arguments: dict) -> bool:
        return True


class AutoDeny(ApprovalInterface):
    """Approves nothing — for testing the refusal path."""

    mode = "auto-deny"

    def request(self, tool_name: str, arguments: dict) -> bool:
        return False


class RecordingApprover(ApprovalInterface):
    """Records requests; answers from a scripted queue (deterministic tests)."""

    mode = "recording"

    def __init__(self, answers: list[bool] | None = None) -> None:
        self.answers = list(answers or [])
        self.requests: list[dict] = []

    def request(self, tool_name: str, arguments: dict) -> bool:
        self.requests.append({"tool": tool_name, "arguments": arguments})
        if not self.answers:
            return False
        return self.answers.pop(0)


def enforce(policy: PermissionPolicy, approvals: ApprovalInterface | None,
            tool_name: str, arguments: dict) -> Decision:
    """Resolve a tool call to a final decision, consulting approvals for 'ask'."""
    decision = policy.check(tool_name, arguments)
    if decision.verdict == "ask":
        if approvals is None:
            return Decision("deny", "approval required but no approval interface configured")
        approved = approvals.request(tool_name, arguments)
        return Decision(
            "allow" if approved else "deny",
            f"human approval: {'granted' if approved else 'refused'}",
        )
    return decision
