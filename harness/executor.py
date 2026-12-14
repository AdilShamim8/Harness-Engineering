"""Executor: run plan steps under retry, timeout and permission control.

The executor is the disciplined half of planner-executor (Module 07):
each step runs through the full gauntlet — schema validation, permission
check, retry/timeout, result normalization, event recording. Steps that
are critical abort the plan; others are skipped and reported.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .permissions import PermissionPolicy, enforce
from .retry import RetryController
from .tools import ToolRegistry


@dataclass
class StepResult:
    step_id: str
    description: str
    ok: bool
    output: str = ""
    error: str | None = None
    skipped: bool = False
    attempts: int = 0
    outcome_unknown: bool = False  # the step timed out and may still have taken effect

    @property
    def status(self) -> str:
        if self.skipped:
            return "skipped"
        return "passed" if self.ok else "failed"


@dataclass
class ExecutionReport:
    task_id: str
    results: list[StepResult] = field(default_factory=list)
    aborted: bool = False
    abort_reason: str = ""

    @property
    def passed(self) -> list[StepResult]:
        return [result for result in self.results if result.ok]

    @property
    def failed(self) -> list[StepResult]:
        return [result for result in self.results if not result.ok and not result.skipped]

    @property
    def all_ok(self) -> bool:
        return not self.failed and not self.aborted


class Executor:
    """Runs plan steps. Like the agent loop, the executor denies by default:
    built without a policy, it allows no tool call."""

    def __init__(self, registry: ToolRegistry, policy=None, approvals=None,
                 retry: RetryController | None = None) -> None:
        self.registry = registry
        self.policy = policy if policy is not None else PermissionPolicy()
        self.approvals = approvals
        self.retry = retry or RetryController()

    def run_step(self, step) -> StepResult:
        if step.tool is None:
            return StepResult(step.step_id, step.description, ok=True,
                              output="no tool assigned; considered complete")
        # A capability that does not exist is a tool error, not a policy decision.
        tool = self.registry.get(step.tool)
        if tool is None:
            return StepResult(step.step_id, step.description, ok=False,
                              error=f"unknown tool '{step.tool}'")
        # permission gate
        decision = enforce(self.policy, self.approvals, step.tool, step.arguments)
        if not decision.allowed:
            return StepResult(step.step_id, step.description, ok=False,
                              error=f"denied: {decision.reason}")
        outcome = self.retry.with_retries(
            lambda: self.registry.execute(step.tool, step.arguments),
            idempotent=tool.idempotent,
        )
        succeeded = outcome.ok and bool(outcome.result.ok)
        if succeeded:
            return StepResult(step.step_id, step.description, ok=True,
                              output=str(outcome.result.render()), attempts=outcome.attempts)
        error = str(outcome.result.error) if outcome.ok else str(outcome.error)
        return StepResult(step.step_id, step.description, ok=False, error=error,
                          attempts=outcome.attempts, outcome_unknown=outcome.outcome_unknown)

    def run_plan(self, plan, on_event=None) -> ExecutionReport:
        report = ExecutionReport(task_id=plan.task_id)
        completed: set[str] = set()
        failed: set[str] = set()
        for step in plan.topological_order():
            blocked_by_failure = any(dep in failed for dep in step.depends_on)
            if blocked_by_failure:
                report.results.append(StepResult(step.step_id, step.description, ok=False,
                                                skipped=True, error="upstream failure"))
                failed.add(step.step_id)
                continue
            if on_event:
                on_event("step_start", step_id=step.step_id, description=step.description)
            result = self.run_step(step)
            report.results.append(result)
            if result.ok:
                completed.add(step.step_id)
            else:
                failed.add(step.step_id)
                if step.critical:
                    report.aborted = True
                    report.abort_reason = f"critical step '{step.step_id}' failed: {result.error}"
                    break
            if on_event:
                on_event("step_end", step_id=step.step_id, status=result.status,
                         attempts=result.attempts)
        return report
