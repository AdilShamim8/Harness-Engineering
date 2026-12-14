"""Verification: the agent proves the work is done before anyone accepts it.

Deterministic checks run against run *artifacts* (tool calls made, files
written, final answer) — never against the agent's own claim of
success. This is the direct countermeasure to "premature victory" (see
research/SOURCES.md, Anthropic essay; and arXiv 2611.28341 on
verification-first oversight).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .spec import TaskSpec


@dataclass
class CheckResult:
    name: str
    passed: bool
    reason: str = ""


@dataclass
class VerificationReport:
    passed: bool
    checks: list[CheckResult] = field(default_factory=list)

    @property
    def failures(self) -> list[CheckResult]:
        return [check for check in self.checks if not check.passed]

    def render(self) -> str:
        lines = [f"verification: {'PASSED' if self.passed else 'FAILED'}"]
        for check in self.checks:
            mark = "✔" if check.passed else "✘"
            lines.append(f"  {mark} {check.name}" + (f" — {check.reason}" if check.reason else ""))
        return "\n".join(lines)


class VerificationEngine:
    """Run a spec's acceptance criteria against artifacts."""

    def verify(self, spec: TaskSpec, artifacts: dict) -> VerificationReport:
        checks = [CheckResult(result.name, result.passed, result.reason) for result in spec.passes(artifacts)]
        return VerificationReport(passed=all(check.passed for check in checks) if checks else False,
                                  checks=checks)

    def verify_all(self, specs: list[TaskSpec], artifacts: dict) -> list[VerificationReport]:
        return [self.verify(spec, artifacts) for spec in specs]


def artifacts_from_run(run_result) -> dict:
    """Standard artifact dictionary from an AgentHarness run result.

    Shape (documented for criterion authors):
      - tool_calls: [{name, ok}]      - files: {path: {content}}
      - final_answer: str             - turns: int
    """
    files = getattr(run_result, "files", {}) or {}
    return {
        "tool_calls": [{"name": call.name, "ok": call.ok} for call in getattr(run_result, "tool_calls", [])],
        "files": {path: {"content": content} for path, content in files.items()},
        "final_answer": getattr(run_result, "final_answer", ""),
        "turns": getattr(run_result, "turns", 0),
    }


def apply_criteria(result, spec: TaskSpec | None, engine: VerificationEngine,
                   verify: bool = True) -> None:
    """Fold the acceptance criteria into a run that has stopped.

    A run that finished by itself (a final answer, or all turns used) is
    judged by its criteria: every criterion passing is a ``verified_success``,
    any failure a ``failed_verification``. A run that stopped early
    (interrupted, deadline, model error, exhausted model budget) keeps its
    stop outcome — the report is still attached for diagnostics, but partial
    work never counts as a success. With no criteria, or with verification
    switched off, a final answer is only what the agent claims.
    """
    finished = result.outcome in ("agent_reported_completion", "turn_budget_exhausted")
    if spec is None or not spec.criteria:
        result.success = finished and result.agent_reported_completion
        return
    if not verify:
        return
    result.verification = engine.verify(spec, artifacts_from_run(result))
    if finished:
        result.success = bool(result.verification.passed)
        result.outcome = "verified_success" if result.success else "failed_verification"
