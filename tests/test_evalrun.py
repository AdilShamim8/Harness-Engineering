"""Tests for the evaluation runner (mini benchmark infrastructure).

Pins the Phase-1f contract:
* reliability is the fraction of tasks passing every trial (not a 0/1 stub);
* undefined metrics (cost per success with no successes, success rate with
  no runs) are ``None``, never ``0.0``;
* every configuration is scored by the same external evaluator, so a
  harness that reports completion without doing the work fails;
* a factory that ignores the task it is running is flagged (D6).
"""

from harness.agent import AgentHarness
from harness.context import ContextManager
from harness.evalrun import ConfigMetrics, EvaluationRunner, HarnessConfig, TaskSuite
from harness.events import EventLog, TickClock
from harness.permissions import PermissionPolicy, Rule, allow_all
from harness.providers import MockModel
from harness.sandbox import WorkspaceSandbox, workspace_tools
from harness.spec import TaskSpec, file_exists
from harness.tools import ToolRegistry


def make_config(name, script, with_policy=True):
    def factory(task):
        sandbox = WorkspaceSandbox()
        registry = ToolRegistry()
        for tool in workspace_tools(sandbox):
            registry.register(tool)
        # The ungated baseline must ask for "no policy" explicitly: the loop
        # itself denies every tool call by default.
        policy = PermissionPolicy([Rule("*_file", "allow", "eval"), Rule("list_files", "allow", "eval")]) \
            if with_policy else allow_all("eval baseline: loop without a permission policy")
        harness = AgentHarness(
            model=MockModel([dict(step) for step in script]),
            registry=registry,
            policy=policy,
            context=ContextManager(system_prompt="eval"),
            sandbox=sandbox,
            event_log=EventLog(clock=TickClock()),
        )
        harness._test_sandbox = sandbox
        return harness

    return HarnessConfig(name=name, description=f"config {name}", factory=factory)


def legacy_config(name, script):
    """A factory that ignores the task argument (the D6 shape)."""

    def factory():
        sandbox = WorkspaceSandbox()
        registry = ToolRegistry()
        for tool in workspace_tools(sandbox):
            registry.register(tool)
        harness = AgentHarness(
            model=MockModel([dict(step) for step in script]),
            registry=registry,
            policy=allow_all("legacy zero-arg factory"),
            context=ContextManager(system_prompt="legacy"),
            sandbox=sandbox,
            event_log=EventLog(clock=TickClock()),
        )
        return harness

    return HarnessConfig(name=name, description=f"legacy {name}", factory=factory)


GOOD_SCRIPT = [
    {"tool_calls": [{"name": "write_file", "arguments": {"path": "a.txt", "content": "x"}}]},
    {"tool_calls": [{"name": "read_file", "arguments": {"path": "a.txt"}}]},
    {"text": "written and verified"},
]
LAZY_SCRIPT = [{"text": "Done, I definitely wrote the file."}]


def make_suite():
    return TaskSuite(
        name="mini",
        origin="synthetic (offline, deterministic mock model)",
        tasks=[
            TaskSpec(task_id="write-verified", prompt="write a.txt and verify",
                     criteria=[file_exists("a.txt")], max_turns=6),
            TaskSpec(task_id="write-again", prompt="write b.txt",
                     criteria=[file_exists("b.txt")], max_turns=6),
        ],
    )


def test_runner_collects_metrics_per_config():
    runner = EvaluationRunner()
    report = runner.run(
        [make_config("good", GOOD_SCRIPT), make_config("lazy", LAZY_SCRIPT)],
        make_suite(),
        trials=1,
    )
    metrics = {m.config: m for m in report.metrics}
    assert metrics["good"].success_rate == 0.5  # only a.txt task passes with this script
    assert metrics["lazy"].success_rate == 0.0
    assert metrics["good"].total_tokens > 0


def test_runner_records_every_task_trial_combination():
    runner = EvaluationRunner()
    report = runner.run([make_config("good", GOOD_SCRIPT)], make_suite(), trials=2)
    assert len(report.records) == 4  # 2 tasks x 2 trials
    assert {(record.task_id, record.trial) for record in report.records} == {
        ("write-verified", 1), ("write-verified", 2),
        ("write-again", 1), ("write-again", 2),
    }


def test_cost_per_success_is_none_when_nothing_succeeds():
    runner = EvaluationRunner()
    report = runner.run([make_config("lazy", LAZY_SCRIPT)], make_suite(), trials=1)
    metrics = report.metrics[0]
    assert metrics.successes == 0
    assert metrics.cost_per_success is None  # undefined, not 0.0 (D3/D14)


def test_success_rate_is_none_for_an_empty_run():
    from harness.evalrun import ConfigMetrics

    empty = ConfigMetrics(config="empty", runs=0)
    assert empty.success_rate is None
    assert empty.reliability is None
    assert empty.cost_per_success is None


def test_reliability_is_the_all_trials_fraction():
    runner = EvaluationRunner()
    # 'good' passes write-verified every trial, never write-again:
    # 1 of 2 tasks passed all trials -> reliability 0.5 (not 0 or 1).
    report = runner.run([make_config("good", GOOD_SCRIPT)], make_suite(), trials=3)
    metrics = report.metrics[0]
    assert metrics.reliability == 0.5
    assert metrics.as_dict()["reliability"] == 0.5


def test_reliability_zero_when_every_task_fails_somewhere():
    runner = EvaluationRunner()
    report = runner.run([make_config("lazy", LAZY_SCRIPT)], make_suite(), trials=2)
    assert report.metrics[0].reliability == 0.0


def test_scoring_is_external_not_the_harness_own_claim():
    """D7: a harness that grades itself (no criteria) must not be able to
    report success. The runner's evaluator judges artifacts; the lazy
    agent's claim counts only as agent_reported, never as success."""
    runner = EvaluationRunner()
    report = runner.run([make_config("lazy", LAZY_SCRIPT)], make_suite(), trials=1)
    record = report.records[0]
    assert record.agent_reported is True  # it claimed completion
    assert record.success is False  # the external evaluator disagrees
    metrics = report.metrics[0]
    assert metrics.reported_completions == 2
    assert metrics.successes == 0


def test_every_config_is_scored_by_the_same_evaluator():
    """A custom judge is applied to every configuration identically — the
    comparison cannot mix judges (D7's criteria-identity threat)."""
    from harness.evalrun import ExternalEvaluator

    class StrictJudge(ExternalEvaluator):
        def judge(self, task, result):
            return False  # rejects everything, for every config

    runner = EvaluationRunner(evaluator=StrictJudge())
    report = runner.run(
        [make_config("good", GOOD_SCRIPT), make_config("lazy", LAZY_SCRIPT)],
        make_suite(),
        trials=1,
    )
    assert all(metrics.successes == 0 for metrics in report.metrics)


def test_legacy_zero_argument_factory_is_flagged():
    runner = EvaluationRunner()
    report = runner.run([legacy_config("legacy", GOOD_SCRIPT)], make_suite(), trials=1)
    assert report.warnings, "a factory that ignores the task must be flagged (D6)"
    assert "ignores the task" in report.warnings[0]


def test_render_table_has_all_configs():
    runner = EvaluationRunner()
    report = runner.run(
        [make_config("good", GOOD_SCRIPT), make_config("lazy", LAZY_SCRIPT)],
        make_suite(),
        trials=1,
    )
    table = report.render_table()
    assert "good" in table and "lazy" in table
    assert "origin: synthetic" in table
    assert "reliable" in table


def test_render_table_shows_undefined_for_missing_rates():
    runner = EvaluationRunner()
    report = runner.run([make_config("lazy", LAZY_SCRIPT)], make_suite(), trials=1)
    table = report.render_table()
    assert "undefined" in table  # cost per success has no successes


def test_lazy_config_shows_tool_failures_zero_but_success_zero():
    runner = EvaluationRunner()
    report = runner.run([make_config("lazy", LAZY_SCRIPT)], make_suite(), trials=1)
    metrics = report.metrics[0]
    assert metrics.successes == 0
    assert metrics.tool_failures == 0  # it never even tried — that is the failure mode


def test_record_outcome_is_preserved():
    runner = EvaluationRunner()
    report = runner.run([make_config("lazy", LAZY_SCRIPT)], make_suite(), trials=1)
    # the harness verified the run and recorded a failed verification;
    # the claim itself was still an agent-reported completion
    assert report.records[0].outcome == "failed_verification"
    assert report.records[0].agent_reported is True


# -- context efficiency (G-10): verified successes per 1k tokens ----------


def test_context_efficiency_computes_verified_success_per_1k_tokens():
    metrics = ConfigMetrics(config="X")
    metrics.runs, metrics.successes, metrics.total_tokens = 9, 6, 2700
    assert metrics.context_efficiency == 2.2222  # 6 successes / 2700 tokens * 1000


def test_context_efficiency_undefined_without_spend_or_runs():
    empty = ConfigMetrics(config="empty")          # no runs
    assert empty.context_efficiency is None
    spent = ConfigMetrics(config="spent")          # runs but zero tokens
    spent.runs, spent.successes, spent.total_tokens = 3, 1, 0
    assert spent.context_efficiency is None
    assert ConfigMetrics(config="y").as_dict()["context_efficiency"] is None


def test_context_efficiency_is_in_as_dict():
    metrics = ConfigMetrics(config="X")
    metrics.runs, metrics.successes, metrics.total_tokens = 9, 6, 2700
    assert metrics.as_dict()["context_efficiency"] == 2.2222
