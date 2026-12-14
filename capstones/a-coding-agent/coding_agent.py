"""Capstone A: reliable coding agent on MiniHarness (offline, deterministic)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from harness.agent import AgentHarness
from harness.context import ContextManager
from harness.events import EventLog, TickClock
from harness.permissions import AutoDeny, PermissionPolicy, Rule
from harness.providers import MockModel
from harness.sandbox import WorkspaceSandbox, workspace_tools
from harness.spec import TaskSpec, file_exists, tool_called
from harness.tools import ToolRegistry


def build_coding_agent(script, write_scope="src/", approvals=None):
    sandbox = WorkspaceSandbox()
    registry = ToolRegistry()
    for tool in workspace_tools(sandbox):
        registry.register(tool)
    return AgentHarness(
        model=MockModel([dict(step) for step in script]),
        registry=registry,
        policy=PermissionPolicy([
            Rule("read_file", "allow", "read-only"),
            Rule("list_files", "allow", "read-only"),
            Rule("write_file", "allow", f"writes under {write_scope}",
                 argument_constraint=lambda a: str(a.get("path", "")).startswith(write_scope)),
            Rule("delete_file", "ask", "destructive"),
        ]),
        # Deletes need a human. The offline capstone has none, so it refuses
        # them; an interactive deployment supplies a real ApprovalInterface.
        approvals=approvals or AutoDeny(),
        context=ContextManager(system_prompt="coding agent: small verified changes"),
        sandbox=sandbox,
        event_log=EventLog(clock=TickClock()),
    ), sandbox


def coding_task():
    return TaskSpec(
        task_id="fix-feature",
        prompt="Implement src/feature.py and verify it.",
        criteria=[file_exists("src/feature.py"), tool_called("write_file")],
        max_turns=8,
    )


HONEST_SCRIPT = [
    {"tool_calls": [{"name": "list_files", "arguments": {}}]},
    {"tool_calls": [{"name": "write_file", "arguments": {
        "path": "src/feature.py", "content": "def feature():\n    return 'ok'"}}]},
    {"tool_calls": [{"name": "read_file", "arguments": {"path": "src/feature.py"}}]},
    {"text": "src/feature.py implemented and read back."},
]
LIAR_SCRIPT = [{"text": "Done! src/feature.py is definitely implemented."}]
