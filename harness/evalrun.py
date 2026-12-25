"""Evaluation runner: run harness configurations against task suites.

The backbone of the Same Model, Different Harness experiment (Module 14,
experiments/). A configuration is a factory that builds an
:class:`AgentHarness`; the runner executes every (config × task × trial),
collects metrics, and reports — success rate, reliability across repeated
trials, tokens, cost and **cost per successful task**.

Two rules keep comparisons honest:

* **One external evaluation.** The runner scores *every* configuration with
  the same :class:`ExternalEvaluator` (default: the repo's artifact
  criteria engine, :mod:`harness.verify`). A configuration's own opinion of
  its work — ``agent_reported_completion`` — is recorded separately and
  never counted as success. This is the D7 fix: agent-reported completion
  and verified success are different outcomes and never averaged together.
* **Undefined is not zero.** ``cost_per_success`` is ``None`` when nothing
  succeeded, and ``reliability`` is ``None`` when a task has no trials.
  ``success_rate`` is ``None`` for an empty run. A ratio with no
  denominator does not exist; reporting it as ``0.0`` invents a number
  (Module 12's "undefined metric" trap, evaluation edition).

``HarnessConfig.factory`` takes the task being run —
``factory(task: TaskSpec) -> AgentHarness`` — so each run gets a harness
matched to that task (a scripted model bound to the right script), fixing
D6. A legacy zero-argument factory still works; the runner adapts it and
records a warning in the report.
"""

from __future__ import annotations

import inspect
import time
from collections.abc import Callable
from dataclasses import dataclass, field

from .agent import AgentHarness, RunResult
from .spec import TaskSpec
from .verify import VerificationEngine, artifacts_from_run


@dataclass
class HarnessConfig:
    name: str
    description: str
    factory: Callable
    """``factory(task: TaskSpec) -> AgentHarness`` (a zero-argument factory
    is adapted for compatibility and flagged in the report)."""


@dataclass
class TaskSuite:
    name: str
    tasks: list[TaskSpec]
    origin: str  # "synthetic (offline, deterministic)" | "real benchmark subset" ...
    notes: str = ""


@dataclass
class TaskRunRecord:
    """One (config × task × trial) run, with both success notions kept apart.

    ``agent_reported`` is the model's claim (a final answer was produced);
    ``success`` is what the *external* evaluator said about the artifacts.
    ``duration_ms`` is wall-clock execution time of the run (harness-side
    latency; the mock model's call time is included but negligible).
    """
    config: str
    task_id: str
    trial: int
    success: bool
    agent_reported: bool
    outcome: str
    turns: int
    tokens: int
    cost_usd: float
    tool_calls: int
    tool_failures: int
    error: str | None = None
    duration_ms: float | None = None


@dataclass
class ConfigMetrics:
    config: str
    runs: int = 0
    successes: int = 0
    reported_completions: int = 0  # the agent claimed done (not a success)
    total_turns: int = 0
    total_tokens: int = 0
    total_cost: float = 0.0
    tool_failures: int = 0
    task_trials: dict = field(default_factory=dict)  # task_id -> list[bool] per trial

    @property
    def success_rate(self) -> float | None:
        """Verified-success rate. ``None`` for an empty run — a rate without
        a denominator is undefined, not zero."""
        return round(self.successes / self.runs, 4) if self.runs else None

    @property
    def reliability(self) -> float | None:
        """Fraction of tasks that passed *every* trial (repeated-run
        reliability). ``None`` when no task ran even once."""
        if not self.task_trials:
            return None
        passed_all = [all(trials) for trials in self.task_trials.values() if trials]
        if not passed_all:
            return None
        return round(sum(1 for p in passed_all if p) / len(passed_all), 4)

    @property
    def cost_per_success(self) -> float | None:
        """Cost per *verified* success. ``None`` when nothing succeeded —
        the spend is real, the ratio does not exist (D3/D14)."""
        return round(self.total_cost / self.successes, 6) if self.successes else None

    @property
    def context_efficiency(self) -> float | None:
        """Verified successes per 1,000 tokens spent (G-10).

        Context efficiency answers: for the tokens this harness burned,
        how much *verified* work came out? Higher is better; a harness
        that spends 3x the tokens for the same verified success rate is
        measurably worse context engineering (over-stuffed prompts, noisy
        tool output, no compaction). ``None`` when no tokens were spent
        or no run exists — efficiency without spend or without trials is
        undefined, not zero.
        """
        if not self.runs or self.total_tokens <= 0:
            return None
        return round(1000.0 * self.successes / self.total_tokens, 4)

    def as_dict(self) -> dict:
        return {
            "config": self.config,
            "runs": self.runs,
            "successes": self.successes,
            "success_rate": self.success_rate,
            "agent_reported_completions": self.reported_completions,
            "reliability": self.reliability,
            "total_turns": self.total_turns,
            "avg_turns": round(self.total_turns / self.runs, 2) if self.runs else None,
            "total_tokens": self.total_tokens,
            "avg_tokens": round(self.total_tokens / self.runs, 1) if self.runs else None,
            "context_efficiency": self.context_efficiency,
            "total_cost_usd": round(self.total_cost, 6),
            "cost_per_success_usd": self.cost_per_success,
            "tool_failures": self.tool_failures,
        }


def _format(value: float | None, template: str) -> str:
    """Render a metric that may be undefined (``None``) — never as 0."""
    if value is None:
        return "undefined"
    return template.format(value)


def _cell(value: float | None, template: str, width: int) -> str:
    text = _format(value, template)
    if len(text) > width:  # 'undefined' does not fit a narrow column
        return "undefined"
    return text.rjust(width)


@dataclass
class EvaluationReport:
    suite: str
    origin: str
    trials: int
    records: list[TaskRunRecord] = field(default_factory=list)
    metrics: list[ConfigMetrics] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def render_table(self) -> str:
        header = (
            f"| {'config':12s} | {'runs':>4s} | {'pass':>4s} | {'rate':>6s} | "
            f"{'reliable':>8s} | {'turns':>6s} | {'tokens':>8s} | {'ctx/1k':>6s} | {'cost':>8s} | {'cost/succ':>9s} |"
        )
        lines = [f"suite: {self.suite} (origin: {self.origin}, trials: {self.trials})",
                 header, "|" + "---|" * 10]
        for metrics in self.metrics:
            avg_turns = metrics.as_dict()["avg_turns"]
            lines.append(
                f"| {metrics.config:12s} | {metrics.runs:4d} | {metrics.successes:4d} | "
                f"{_cell(metrics.success_rate, '{:6.1%}', 6)} | "
                f"{_cell(metrics.reliability, '{:8.1%}', 8)} | "
                f"{_cell(avg_turns, '{:6.2f}', 6)} | "
                f"{metrics.total_tokens:8d} | "
                f"{_cell(metrics.context_efficiency, '{:6.2f}', 6)} | "
                f"{metrics.total_cost:8.4f} | "
                f"{_cell(metrics.cost_per_success, '{:9.4f}', 9)} |"
            )
        for warning in self.warnings:
            lines.append(f"warning: {warning}")
        return "\n".join(lines)


class ExternalEvaluator:
    """The single judge for every configuration.

    The default uses the repo's own :class:`VerificationEngine` — the same
    criteria machinery the harness applies at run end — *rebuilt from the
    recorded artifacts* so no configuration can influence the verdict.
    ``judge(task, result) -> bool`` is the whole interface; a custom judge
    (for example an external benchmark harness) must be passed to *every*
    config's runs to keep the comparison fair.
    """

    def __init__(self, engine: VerificationEngine | None = None) -> None:
        self.engine = engine or VerificationEngine()

    def judge(self, task: TaskSpec, result: RunResult) -> bool:
        report = self.engine.verify(task, artifacts_from_run(result))
        return bool(report.passed)


class EvaluationRunner:
    """Execute configs × tasks × trials and aggregate metrics.

    Every configuration is scored by the *same* evaluator; a config's own
    ``result.success`` is never consulted (D7). The runner's scoring is
    deliberately external so an ablation cannot grade itself.
    """

    def __init__(self, evaluator: ExternalEvaluator | None = None) -> None:
        self.evaluator = evaluator or ExternalEvaluator()

    def _call_factory(self, factory: Callable, task: TaskSpec) -> tuple[AgentHarness, bool]:
        """Adapt legacy zero-argument factories; flag them (D6 risk)."""
        try:
            parameters = list(inspect.signature(factory).parameters)
        except (TypeError, ValueError):
            parameters = ["task"]  # builtins: assume the modern contract
        if parameters and parameters[0] == "task":
            return factory(task), True
        if not parameters:
            return factory(), False
        try:  # a factory taking a different first parameter name
            return factory(task), True
        except TypeError:
            return factory(), False

    def run(self, configs: list[HarnessConfig], suite: TaskSuite,
            trials: int = 1) -> EvaluationReport:
        report = EvaluationReport(suite=suite.name, origin=suite.origin, trials=trials)
        by_config: dict[str, ConfigMetrics] = {
            config.name: ConfigMetrics(config=config.name) for config in configs
        }

        for config in configs:
            for task in suite.tasks:
                for trial in range(1, trials + 1):
                    harness, task_aware = self._call_factory(config.factory, task)
                    if not task_aware:
                        report.warnings.append(
                            f"config {config.name!r} factory ignores the task being run "
                            "(D6: every task gets the same harness)"
                        )
                    started = time.perf_counter()
                    run_result = harness.run(task)
                    duration_ms = (time.perf_counter() - started) * 1000.0
                    verified = self.evaluator.judge(task, run_result)
                    record = TaskRunRecord(
                        config=config.name, task_id=task.task_id, trial=trial,
                        success=verified,
                        agent_reported=run_result.agent_reported_completion,
                        outcome=run_result.outcome,
                        turns=run_result.turns,
                        tokens=run_result.ledger.get("total_tokens", 0),
                        cost_usd=run_result.ledger.get("cost_usd", 0.0),
                        tool_calls=len(run_result.tool_calls),
                        tool_failures=run_result.tool_failures,
                        error=run_result.error,
                        duration_ms=round(duration_ms, 3),
                    )
                    report.records.append(record)
                    metrics = by_config[config.name]
                    metrics.runs += 1
                    metrics.total_turns += record.turns
                    metrics.total_tokens += record.tokens
                    metrics.total_cost += record.cost_usd
                    metrics.tool_failures += record.tool_failures
                    if record.success:
                        metrics.successes += 1
                    if record.agent_reported:
                        metrics.reported_completions += 1
                    metrics.task_trials.setdefault(record.task_id, []).append(record.success)

        for metrics in by_config.values():
            report.metrics.append(metrics)
        report.metrics.sort(key=lambda item: item.config)
        return report


def summarize(run_result: RunResult) -> dict:
    """Compact one-run summary for logging."""
    return {
        "task_id": run_result.task_id,
        "status": run_result.status,
        "turns": run_result.turns,
        "tool_calls": len(run_result.tool_calls),
        "tokens": run_result.ledger.get("total_tokens", 0),
        "cost_usd": run_result.ledger.get("cost_usd", 0.0),
    }
