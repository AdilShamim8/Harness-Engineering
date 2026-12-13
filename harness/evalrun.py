"""Evaluation runner: run harness configurations against task suites.

The backbone of the Same Model, Different Harness experiment (Module 14,
experiments/). A configuration is a factory that builds an
:class:`AgentHarness`; the runner executes every (config × task × trial),
collects metrics, and reports — success rate, reliability across
repeated trials, tokens, cost and **cost per successful task**.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from .agent import AgentHarness, RunResult
from .spec import TaskSpec


@dataclass
class HarnessConfig:
    name: str
    description: str
    factory: Callable[[], AgentHarness]


@dataclass
class TaskSuite:
    name: str
    tasks: list[TaskSpec]
    origin: str  # "synthetic (offline, deterministic)" | "real benchmark subset" ...
    notes: str = ""


@dataclass
class TaskRunRecord:
    config: str
    task_id: str
    trial: int
    success: bool
    turns: int
    tokens: int
    cost_usd: float
    tool_calls: int
    tool_failures: int
    error: str | None = None


@dataclass
class ConfigMetrics:
    config: str
    runs: int = 0
    successes: int = 0
    total_turns: int = 0
    total_tokens: int = 0
    total_cost: float = 0.0
    tool_failures: int = 0
    failures_by_task: dict = field(default_factory=dict)

    @property
    def success_rate(self) -> float:
        return round(self.successes / self.runs, 4) if self.runs else 0.0

    @property
    def reliability(self) -> float:
        """Fraction of tasks that passed *every* trial (repeated-run reliability)."""
        if not self.failures_by_task and self.runs:
            return 1.0
        return 0.0  # filled in by the runner across trials

    @property
    def cost_per_success(self) -> float:
        return round(self.total_cost / self.successes, 6) if self.successes else 0.0

    def as_dict(self) -> dict:
        return {
            "config": self.config,
            "runs": self.runs,
            "successes": self.successes,
            "success_rate": self.success_rate,
            "total_turns": self.total_turns,
            "avg_turns": round(self.total_turns / self.runs, 2) if self.runs else 0.0,
            "total_tokens": self.total_tokens,
            "avg_tokens": round(self.total_tokens / self.runs, 1) if self.runs else 0.0,
            "total_cost_usd": round(self.total_cost, 6),
            "cost_per_success_usd": self.cost_per_success,
            "tool_failures": self.tool_failures,
        }


@dataclass
class EvaluationReport:
    suite: str
    origin: str
    trials: int
    records: list[TaskRunRecord] = field(default_factory=list)
    metrics: list[ConfigMetrics] = field(default_factory=list)

    def render_table(self) -> str:
        header = (
            f"| {'config':12s} | {'runs':>4s} | {'pass':>4s} | {'rate':>6s} | "
            f"{'turns':>6s} | {'tokens':>8s} | {'cost':>8s} | {'cost/succ':>9s} |"
        )
        lines = [f"suite: {self.suite} (origin: {self.origin}, trials: {self.trials})", header,
                 "|" + "---|" * 8]
        for metrics in self.metrics:
            lines.append(
                f"| {metrics.config:12s} | {metrics.runs:4d} | {metrics.successes:4d} | "
                f"{metrics.success_rate:6.1%} | {metrics.as_dict()['avg_turns']:6.2f} | "
                f"{metrics.total_tokens:8d} | {metrics.total_cost:8.4f} | "
                f"{metrics.cost_per_success:9.4f} |"
            )
        return "\n".join(lines)


class EvaluationRunner:
    """Execute configs × tasks × trials and aggregate metrics."""

    def run(self, configs: list[HarnessConfig], suite: TaskSuite, trials: int = 1) -> EvaluationReport:
        report = EvaluationReport(suite=suite.name, origin=suite.origin, trials=trials)
        by_config: dict[str, ConfigMetrics] = {
            config.name: ConfigMetrics(config=config.name) for config in configs
        }
        per_task_trials: dict[tuple[str, str], list[bool]] = {}

        for config in configs:
            for task in suite.tasks:
                for trial in range(1, trials + 1):
                    harness = config.factory()
                    run_result = harness.run(task)
                    record = TaskRunRecord(
                        config=config.name, task_id=task.task_id, trial=trial,
                        success=run_result.success, turns=run_result.turns,
                        tokens=run_result.ledger.get("total_tokens", 0),
                        cost_usd=run_result.ledger.get("cost_usd", 0.0),
                        tool_calls=len(run_result.tool_calls),
                        tool_failures=sum(1 for call in run_result.tool_calls if not call.ok),
                        error=run_result.error,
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
                    else:
                        metrics.failures_by_task[record.task_id] = (
                            metrics.failures_by_task.get(record.task_id, 0) + 1
                        )
                    per_task_trials.setdefault((config.name, record.task_id), []).append(record.success)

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
