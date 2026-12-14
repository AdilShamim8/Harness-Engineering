#!/usr/bin/env python3
"""Module 07 example: a plan, a DAG, an injected failure, and policy.

Configuration 1: fetch_sales fails transiently once (rate limit), the
retry gauntlet recovers it, the plan completes and the (critical,
non-idempotent) email step runs last.
Configuration 2: fetch_sales fails persistently -> the critical
dependency fails -> the plan aborts BEFORE the email step ever runs.

Run from the repository root:
    python chapters/module-07/examples/run_example.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from harness.executor import Executor  # noqa: E402
from harness.permissions import PermissionPolicy, Rule  # noqa: E402
from harness.planner import TemplatePlanner  # noqa: E402
from harness.retry import FlakyOperation, RetryController  # noqa: E402
from harness.tools import Tool, ToolRegistry  # noqa: E402


def build_registry(fail_times: int) -> ToolRegistry:
    registry = ToolRegistry()
    flaky = FlakyOperation(fail_times=fail_times)

    def fetch_sales(week: int):
        flaky()  # transient upstream failures (rate limiting)
        return {"rows": 42 * week}

    registry.register(Tool(
        name="fetch_sales",
        description="Fetch sales data (rate-limited upstream).",
        input_schema={"week": {"type": "int", "required": True}},
        handler=fetch_sales,
    ))
    registry.register(Tool(
        name="fetch_support",
        description="Fetch support ticket counts.",
        input_schema={"week": {"type": "int", "required": True}},
        handler=lambda week: {"tickets": 7 * week},
    ))
    registry.register(Tool(
        name="email_report",
        description="Email the report to stakeholders. NOT idempotent.",
        input_schema={"to": {"type": "string", "required": True}},
        handler=lambda to: {"emailed": to},
        idempotent=False,
        risky=True,
    ))
    return registry


PLAN_STEPS = [
    {"step_id": "sales", "description": "fetch sales data", "tool": "fetch_sales",
     "arguments": {"week": 42}},
    {"step_id": "support", "description": "fetch support data", "tool": "fetch_support",
     "arguments": {"week": 42}},
    {"step_id": "email", "description": "email the report", "tool": "email_report",
     "arguments": {"to": "stakeholders@corp.example"}, "depends_on": ["sales", "support"],
     "critical": True},
]


def run_configuration(name: str, fail_times: int) -> None:
    print(f"--- {name} ---")
    registry = build_registry(fail_times)
    # The executor denies by default, so the plan states what it may do. A
    # deployment would put email_report on an "ask" rule with a human approver.
    executor = Executor(
        registry,
        policy=PermissionPolicy([
            Rule("fetch_*", "allow", "read-only data fetches"),
            Rule("email_report", "allow", "offline example: no human in the loop"),
        ]),
        retry=RetryController(max_attempts=3, base_delay=0.0),
    )
    plan = TemplatePlanner().plan("weekly report", hint_steps=PLAN_STEPS)
    report = executor.run_plan(plan)
    for result in report.results:
        extra = f" attempts={result.attempts}" if result.ok and result.attempts > 1 else ""
        reason = f" error={result.error}" if result.error else ""
        print(f"  {result.step_id:8s} {result.status:8s}{extra}{reason}")
    print(f"  plan: aborted={report.aborted}"
          + (f" ({report.abort_reason})" if report.abort_reason else ""))
    print()


def main() -> None:
    run_configuration("1. transient failure, retry recovers, email runs", fail_times=1)
    run_configuration("2. persistent failure, plan aborts BEFORE email", fail_times=99)
    print("Takeaway: ordering + criticality + idempotency policy = the email")
    print("only ever runs after its inputs exist. Orchestration, not model behavior.")


if __name__ == "__main__":
    main()
