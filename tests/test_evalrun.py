"""Tests for the evaluation runner (mini benchmark infrastructure)."""

from harness.agent import AgentHarness
from harness.context import ContextManager
from harness.evalrun import EvaluationRunner, HarnessConfig, TaskSuite
from harness.events import EventLog, TickClock
from harness.permissions import PermissionPolicy, Rule, allow_all
from harness.providers import MockModel
from harness.sandbox import WorkspaceSandbox, workspace_tools
from harness.spec import TaskSpec, file_exists
from harness.tools import ToolRegistry


def make_config(name, script, with_policy=True):
    def factory():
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


def teardown_config(report):
    # workspaces are per-factory; nothing shared to clean here
    return report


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


def test_cost_per_success_derived_metric():
    runner = EvaluationRunner()
    report = runner.run([make_config("good", GOOD_SCRIPT)], make_suite(), trials=1)
    metrics = report.metrics[0]
    assert metrics.as_dict()["cost_per_success_usd"] == 0.0  # mock model is free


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


def test_lazy_config_shows_tool_failures_zero_but_success_zero():
    runner = EvaluationRunner()
    report = runner.run([make_config("lazy", LAZY_SCRIPT)], make_suite(), trials=1)
    metrics = report.metrics[0]
    assert metrics.successes == 0
    assert metrics.tool_failures == 0  # it never even tried — that is the failure mode
