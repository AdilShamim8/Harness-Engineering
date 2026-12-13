"""Offline guarantee: the core must make zero network calls.

P3 in docs/QUALITY-STANDARDS.md. The suite monkeypatches sockets: any
attempt to open a network connection fails the test loudly.
"""

import socket

import pytest

from harness.agent import AgentHarness
from harness.context import ContextManager
from harness.events import EventLog, TickClock
from harness.permissions import AutoApprove, PermissionPolicy, Rule
from harness.providers import HostedProvider, MockModel
from harness.sandbox import WorkspaceSandbox, workspace_tools
from harness.tools import ToolRegistry


@pytest.fixture()
def no_network(monkeypatch):
    def guarded(*args, **kwargs):
        raise AssertionError(
            "network access attempted in offline test — "
            "the MiniHarness core must run without sockets"
        )

    monkeypatch.setattr(socket, "socket", guarded)
    monkeypatch.setattr(socket, "create_connection", guarded)


def test_full_agent_run_needs_no_sockets(no_network):
    sandbox = WorkspaceSandbox()
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    harness = AgentHarness(
        model=MockModel([
            {"tool_calls": [{"name": "write_file", "arguments": {"path": "x.txt", "content": "offline"}}]},
            {"text": "written offline"},
        ]),
        registry=registry,
        policy=PermissionPolicy([Rule("*_file", "allow", "offline test")]),
        approvals=AutoApprove(),
        context=ContextManager(system_prompt="offline"),
        sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
    )
    result = harness.run("write x.txt")
    assert result.success
    sandbox.destroy()


def test_hosted_provider_blocked_without_flag(no_network, monkeypatch):
    monkeypatch.delenv("HARNESS_ALLOW_NETWORK", raising=False)
    with pytest.raises(PermissionError):
        HostedProvider(base_url="https://example.invalid", model_name="x")


def test_core_modules_import_without_side_effects(no_network):
    import harness.accounting  # noqa: F401
    import harness.agent  # noqa: F401
    import harness.checkpoints  # noqa: F401
    import harness.context  # noqa: F401
    import harness.events  # noqa: F401
    import harness.executor  # noqa: F401
    import harness.inventory  # noqa: F401
    import harness.permissions  # noqa: F401
    import harness.planner  # noqa: F401
    import harness.providers  # noqa: F401
    import harness.replay  # noqa: F401
    import harness.retry  # noqa: F401
    import harness.sandbox  # noqa: F401
    import harness.spec  # noqa: F401
    import harness.state  # noqa: F401
    import harness.tools  # noqa: F401
    import harness.verify  # noqa: F401
