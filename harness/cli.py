"""MiniHarness command line.

Commands:
    demo                 Run the built-in deterministic agent demo (offline).
    run --task TEXT      Run a task through the demo harness.
    replay --log PATH    Re-render a JSONL event log as a timeline.
    eval                 Run the mini evaluation suite (Same Model, Different
                         Harness in miniature; full version in experiments/).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .agent import AgentHarness
from .context import ContextManager
from .events import EventLog, TickClock
from .permissions import PermissionPolicy, RecordingApprover, Rule, allow_all
from .providers import MockModel
from .replay import replay
from .sandbox import WorkspaceSandbox, workspace_tools


def build_demo_harness(workspace_root: Path | None = None) -> AgentHarness:
    """The standard demo configuration: mock model + sandbox tools + policy.

    The mock model script demonstrates a healthy agent trajectory:
    explore → write a file → verify by reading it back → final answer.
    """
    sandbox = WorkspaceSandbox(root=workspace_root)
    registry_tools = workspace_tools(sandbox)
    from .tools import ToolRegistry

    registry = ToolRegistry()
    for tool in registry_tools:
        registry.register(tool)

    policy = PermissionPolicy([
        Rule("read_file", "allow", "read-only within sandbox"),
        Rule("list_files", "allow", "listing within sandbox"),
        Rule("write_file", "allow", "writes confined to sandbox"),
        Rule("delete_file", "deny", "destructive tools are out of scope for the demo"),
    ])
    approvals = RecordingApprover([True])  # scripted, not automatic: one grant,
    # then the queue runs dry and further asks are refused — approval here is
    # a recorded decision, never a standing "yes"

    script = [
        {"tool_calls": [{"name": "list_files", "arguments": {}}]},
        {"tool_calls": [{"name": "write_file", "arguments": {
            "path": "notes/hello.txt", "content": "Harness engineering: reliable by construction."}}]},
        {"tool_calls": [{"name": "read_file", "arguments": {"path": "notes/hello.txt"}}]},
        {"text": "I created notes/hello.txt and verified its content by reading it back. Task complete."},
    ]

    context = ContextManager(
        system_prompt=(
            "You are MiniHarness's demo agent. Work in small verified steps: "
            "inspect, act, verify, then report. Never claim completion without verification."
        )
    )
    return AgentHarness(
        model=MockModel(script),
        registry=registry,
        policy=policy,
        approvals=approvals,
        context=context,
        sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
    )


def cmd_demo(args: argparse.Namespace) -> int:
    harness = build_demo_harness(workspace_root=Path(args.workspace) if args.workspace else None)
    result = harness.run("Create a workspace note and verify it.")
    print(replay(harness.events))
    print()
    print(f"status        : {result.status}")
    print(f"final answer  : {result.final_answer}")
    print(f"tool calls    : {len(result.tool_calls)} "
          f"({sum(1 for call in result.tool_calls if call.ok)} ok)")
    print(f"files written : {', '.join(result.files) or '(none)'}")
    print(f"turns         : {result.turns} | events: {result.event_count}")
    print(f"tokens        : {result.ledger.get('total_tokens', 0)}")
    return 0 if result.success else 1


def cmd_run(args: argparse.Namespace) -> int:
    harness = build_demo_harness()
    result = harness.run(args.task)
    print("note         : the model is scripted (deterministic demo); it ignores the")
    print("               task text and replays the built-in demo trajectory. Pass a")
    print("               hosted model (HARNESS_ALLOW_NETWORK=1) for a real task run.")
    print(f"status       : {result.status}")
    print(f"final answer : {result.final_answer}")
    return 0 if result.success else 1


def cmd_replay(args: argparse.Namespace) -> int:
    log = EventLog.from_jsonl(Path(args.log).read_text(encoding="utf-8"))
    print(replay(log))
    return 0


def cmd_eval(args: argparse.Namespace) -> int:
    from .evalrun import EvaluationRunner, HarnessConfig, TaskSuite
    from .spec import TaskSpec, tool_called

    def config_minimal(task) -> AgentHarness:
        """Bare loop: tools, no policy (an explicit allow-all — the loop itself
        denies by default), no verification mindset, no read-back."""
        from .tools import ToolRegistry

        sandbox = WorkspaceSandbox()
        registry = ToolRegistry()
        for tool in workspace_tools(sandbox):
            registry.register(tool)
        script = [{"tool_calls": [{"name": "write_file", "arguments": {
            "path": "out.txt", "content": "result"}}]},
            {"text": "done"}]
        return AgentHarness(
            model=MockModel(script), registry=registry, sandbox=sandbox,
            policy=allow_all("ablation: bare loop without a permission policy"),
        )

    def config_verified(task) -> AgentHarness:
        """Full loop: policy + verification mindset + read-back."""
        return build_demo_harness()

    tasks = TaskSuite(
        name="cli-eval-demo",
        origin="synthetic (offline, deterministic mock model)",
        tasks=[
            TaskSpec(
                task_id="write-verified",
                prompt="Write notes/hello.txt then verify by reading it back.",
                criteria=[tool_called("write_file"), tool_called("read_file")],
                max_turns=6,
            )
        ],
    )
    report = EvaluationRunner().run(
        [HarnessConfig("minimal", "bare loop", config_minimal),
         HarnessConfig("verified", "policy + verify", config_verified)],
        tasks,
        trials=1,
    )
    print(report.render_table())
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="miniharness", description="MiniHarness agent runtime")
    subparsers = parser.add_subparsers(dest="command")

    demo = subparsers.add_parser("demo", help="run the deterministic offline demo")
    demo.add_argument("--workspace", default=None, help="workspace directory (default: temp dir)")
    demo.set_defaults(func=cmd_demo)

    run_ = subparsers.add_parser("run", help="run a single task")
    run_.add_argument("--task", required=True)
    run_.set_defaults(func=cmd_run)

    replay_ = subparsers.add_parser("replay", help="replay a JSONL event log")
    replay_.add_argument("--log", required=True)
    replay_.set_defaults(func=cmd_replay)

    eval_ = subparsers.add_parser("eval", help="run the miniature evaluation suite")
    eval_.set_defaults(func=cmd_eval)

    args = parser.parse_args(argv)
    if not hasattr(args, "func"):
        parser.print_help()
        return 2
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
