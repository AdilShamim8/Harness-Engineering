"""Permissions and approval gates.

Deny by default (ADR-004): a tool call without an explicit allow rule is
refused. Rules match tool names with glob patterns (``*`` and ``?``) and may
constrain arguments. Sensitive actions route to an
:class:`ApprovalInterface` — the human-in-the-loop control point every
production harness needs (Module 08).

Every failure in this module fails *closed*: a rule that cannot be evaluated,
an approval system that raises, or an approver that does not answer a plain
``True`` all end in a denial. An unavailable policy never widens access.
"""

from __future__ import annotations

import fnmatch
from dataclasses import dataclass

VERDICTS = ("allow", "deny", "ask")


@dataclass
class Decision:
    """A structured policy decision, safe to write to an event log."""

    verdict: str  # allow | deny | ask
    reason: str = ""
    matched_rule: str = ""  # the tool pattern that decided, "" when the default deny applied
    approved: bool | None = None  # True/False when an approval was consulted

    @property
    def allowed(self) -> bool:
        return self.verdict == "allow"

    def to_dict(self) -> dict:
        return {
            "verdict": self.verdict,
            "reason": self.reason,
            "matched_rule": self.matched_rule,
            "approved": self.approved,
        }


@dataclass
class Rule:
    """One policy rule. ``tool`` is a glob pattern (``*`` and ``?``)."""

    tool: str
    verdict: str  # allow | deny | ask
    reason: str = ""
    argument_constraint: object = None  # callable(dict) -> bool; rule applies only if it passes

    def __post_init__(self) -> None:
        if self.verdict not in VERDICTS:
            raise ValueError(
                f"invalid verdict {self.verdict!r} in rule for {self.tool!r}; expected one of {VERDICTS}"
            )

    def matches(self, tool_name: str, arguments: dict) -> bool:
        if not isinstance(tool_name, str) or not fnmatch.fnmatchcase(tool_name, self.tool):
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

    @classmethod
    def allow(cls, *tools: str, reason: str = "explicit allowlist") -> PermissionPolicy:
        """An allowlist of exact tool names — the common safe starting point."""
        return cls([Rule(tool, "allow", reason) for tool in tools])

    def check(self, tool_name: str, arguments: dict | None = None) -> Decision:
        arguments = arguments if isinstance(arguments, dict) else {}
        for rule in self.rules:
            try:
                matched = rule.matches(tool_name, arguments)
            except Exception as err:  # noqa: BLE001 - a broken rule must not widen access
                return Decision(
                    "deny",
                    f"rule for {rule.tool!r} could not be evaluated "
                    f"({type(err).__name__}); denied",
                    matched_rule=rule.tool,
                )
            if matched:
                return Decision(rule.verdict, rule.reason, matched_rule=rule.tool)
        return Decision("deny", f"no rule allows tool '{tool_name}' (deny by default)")


def allow_all(reason: str) -> PermissionPolicy:
    """A policy that allows every tool. The reason is mandatory and is written
    to every decision, so an allow-all baseline can never be created silently.
    Use only for isolated baselines and tests — never around destructive tools."""
    if not reason or not reason.strip():
        raise ValueError("allow_all needs a reason that explains why every tool is permitted")
    return PermissionPolicy([Rule("*", "allow", reason)])


class ApprovalInterface:
    """Human (or automated) approval for 'ask' verdicts."""

    mode: str = "interface"

    def request(self, tool_name: str, arguments: dict) -> bool:
        raise NotImplementedError


class AutoApprove(ApprovalInterface):
    """Approves exactly the tools named at construction; refuses everything else.

    The allowlist is the safety property. Putting a destructive tool on an
    ``ask`` rule does not grant it: the tool must also be listed here, in
    reviewable code. ``AutoApprove()`` with no names approves nothing.
    """

    mode = "auto-approve"

    def __init__(self, *allowed_tools: str) -> None:
        self.allowed = frozenset(allowed_tools)
        self.requests: list[dict] = []

    def request(self, tool_name: str, arguments: dict) -> bool:
        self.requests.append({"tool": tool_name, "arguments": arguments})
        return tool_name in self.allowed


class AutoDeny(ApprovalInterface):
    """Approves nothing — for testing the refusal path."""

    mode = "auto-deny"

    def request(self, tool_name: str, arguments: dict) -> bool:
        return False


class RecordingApprover(ApprovalInterface):
    """Records requests; answers from a scripted queue (deterministic tests).
    An empty queue refuses — running out of scripted answers never grants."""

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
    if decision.verdict != "ask":
        return decision
    if approvals is None:
        return Decision(
            "deny",
            "approval required but no approval interface configured",
            matched_rule=decision.matched_rule,
        )
    try:
        approved = approvals.request(tool_name, arguments) is True
    except Exception as err:  # noqa: BLE001 - a failing approval system must not grant
        return Decision(
            "deny",
            f"approval system failed ({type(err).__name__}); denied",
            matched_rule=decision.matched_rule,
            approved=False,
        )
    return Decision(
        "allow" if approved else "deny",
        f"human approval: {'granted' if approved else 'refused'}",
        matched_rule=decision.matched_rule,
        approved=approved,
    )
