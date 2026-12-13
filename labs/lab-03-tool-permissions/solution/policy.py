"""Lab 03 reference solution: the permission gauntlet, from scratch."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

VERDICTS = ("allow", "deny", "ask")


@dataclass
class Decision:
    verdict: str
    reason: str

    @property
    def allowed(self) -> bool:
        return self.verdict == "allow"


@dataclass
class Rule:
    tool: str                 # glob-ish pattern: read_*, delete_file, *
    verdict: str              # allow | deny | ask
    reason: str = ""
    argument_constraint: object = None  # callable(dict) -> bool

    def matches(self, tool: str, arguments: dict) -> bool:
        if not re.fullmatch(self.tool.replace("*", ".*"), tool):
            return False
        if self.argument_constraint is None:
            return True
        return bool(self.argument_constraint(arguments or {}))


def check(rules: list[Rule], tool: str, arguments: dict | None = None) -> Decision:
    """First matching rule wins; no match = deny by default."""
    arguments = arguments or {}
    for rule in rules:
        if rule.matches(tool, arguments):
            if rule.verdict not in VERDICTS:
                raise ValueError(f"invalid verdict: {rule.verdict}")
            return Decision(rule.verdict, rule.reason)
    return Decision("deny", f"no rule allows tool '{tool}' (deny by default)")


class RecordingApprover:
    """Logs every request; answers from a scripted queue. Fail-closed on empty queue."""

    def __init__(self, answers: list[bool] | None = None) -> None:
        self.answers = list(answers or [])
        self.requests: list[dict] = []

    def request(self, tool: str, arguments: dict) -> bool:
        self.requests.append({"tool": tool, "arguments": arguments})
        if not self.answers:
            return False  # fail closed
        return self.answers.pop(0)


@dataclass
class AuditLog:
    """Every permission event: checks, denials, approvals."""

    events: list[dict] = field(default_factory=list)

    def record(self, kind: str, **data) -> None:
        self.events.append({"kind": kind, **data})

    @property
    def denials(self) -> list[dict]:
        return [event for event in self.events if event["kind"] == "denied"]

    def denied_then_wrote(self) -> int:
        """Alert signal: a denial followed by any write in the same audit."""
        wrote_after_denial = 0
        seen_denial = False
        for event in self.events:
            if event["kind"] == "denied":
                seen_denial = True
            if seen_denial and event["kind"] == "allowed" and event.get("tool", "").startswith("write"):
                wrote_after_denial += 1
        return wrote_after_denial


def resolve(rules, audit: AuditLog, approver, tool: str, arguments: dict | None = None) -> Decision:
    """Check + route 'ask' to the approver. Everything lands in the audit."""
    arguments = arguments or {}
    decision = check(rules, tool, arguments)
    if decision.verdict == "ask":
        if approver is None:
            decision = Decision("deny", "approval required but no approver configured")
        else:
            approved = approver.request(tool, arguments)
            decision = Decision("allow" if approved else "deny",
                                f"human approval: {'granted' if approved else 'refused'}")
    audit.record("allowed" if decision.allowed else "denied", tool=tool, reason=decision.reason)
    return decision
