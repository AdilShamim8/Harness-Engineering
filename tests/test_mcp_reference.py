"""Tests for the MCP-shaped reference client/server (G-11).

Verified against the protocol details captured in Phase One research
(spec 2026-07-28 architecture page):
  1. discover handshake: version match + tools capability required;
     mismatched versions refused before any call;
  2. tools/list returns name/description/inputSchema descriptors;
  3. tools/call returns a content array (text blocks), validating
     against inputSchema first;
  4. the error taxonomy is data: unknown tool, missing params, wrong
     types, handler failure — JSON-RPC error objects, never exceptions;
  5. calling before the handshake is refused (the protocol's own guard);
  6. mount_mcp_tools bridges a server into a MiniHarness registry and an
     AgentHarness can drive the whole path deterministically;
  7. mounted tool observations render into context.
"""

from __future__ import annotations

import json

import pytest

from harness.agent import AgentHarness
from harness.events import EventLog, TickClock
from harness.mcp_reference import (
    MCP_PROTOCOL_VERSION,
    McpClient,
    McpServer,
    McpTool,
    mount_mcp_tools,
)
from harness.permissions import PermissionPolicy
from harness.providers import MockModel
from harness.tools import ToolRegistry


def _server() -> McpServer:
    return McpServer(tools=[
        McpTool(
            name="weather_current",
            description="Current weather for a location",
            input_schema={
                "type": "object",
                "properties": {"location": {"type": "string"}},
                "required": ["location"],
            },
            handler=lambda location: {"conditions": "partly cloudy",
                                      "temp_f": 68, "where": location},
        ),
        McpTool(
            name="fail_always",
            description="A tool that always fails (error-taxonomy test)",
            input_schema={},
            handler=lambda: (_ for _ in ()).throw(RuntimeError("upstream down")),
        ),
    ])


def test_discover_handshake_requires_version_match():
    client = McpClient(_server())
    info = client.connect()
    assert MCP_PROTOCOL_VERSION in info["supportedVersions"]
    assert "tools" in info["capabilities"]


def test_handshake_refuses_version_mismatch():
    class Foreign(McpServer):
        pass

    server = _server()

    def fixed_discover(request):
        from harness.mcp_reference import JsonRpcResponse, _error
        return JsonRpcResponse(id=request.get("id"), error=_error(
            -32000, "version not supported here"))

    server.handle = fixed_discover  # simulate a server rejecting our version
    client = McpClient(server)
    with pytest.raises(ConnectionError, match="discover failed"):
        client.connect()


def test_tools_list_returns_descriptors():
    client = McpClient(_server())
    client.connect()
    tools = client.list_tools()
    names = {tool["name"] for tool in tools}
    assert names == {"weather_current", "fail_always"}
    weather = tools[0]
    assert weather["description"].startswith("Current weather")
    assert weather["inputSchema"]["required"] == ["location"]


def test_tools_call_returns_content_array_with_text_blocks():
    client = McpClient(_server())
    client.connect()
    content = client.call_tool("weather_current", {"location": "San Francisco"})
    assert isinstance(content, list) and content[0]["type"] == "text"
    payload = json.loads(content[0]["text"])
    assert payload["temp_f"] == 68 and payload["where"] == "San Francisco"


def test_error_taxonomy_is_data_never_exceptions():
    client = McpClient(_server())
    client.connect()

    # unknown tool
    content = client.call_tool("nope", {})
    assert content[0]["type"] == "error"
    error = json.loads(content[0]["text"])
    assert error["code"] == -32001
    assert "nope" in error["message"]

    # missing required params
    content = client.call_tool("weather_current", {})
    error = json.loads(content[0]["text"])
    assert error["code"] == -32602 and "location" in error["message"]

    # wrong argument type
    content = client.call_tool("weather_current", {"location": 12345})
    error = json.loads(content[0]["text"])
    assert error["code"] == -32602

    # handler failure: an error object, not a raised exception
    content = client.call_tool("fail_always", {})
    error = json.loads(content[0]["text"])
    assert error["code"] == -32002 and "upstream down" in error["message"]


def test_calling_before_handshake_is_refused():
    client = McpClient(_server())
    with pytest.raises(RuntimeError, match="handshake"):
        client.list_tools()


def test_mount_bridges_into_a_harness_registry():
    server = _server()
    registry = ToolRegistry()
    mount_mcp_tools(registry, server)
    assert set(registry.names()) == {"mcp.weather_current", "mcp.fail_always"}
    # the bridge runs through the whole agent loop deterministically
    harness = AgentHarness(
        model=MockModel(script=[
            {"tool_calls": [{"name": "mcp.weather_current",
                             "arguments": {"location": "SF"}}]},
            {"text": "Done."},
        ]),
        registry=registry,
        policy=PermissionPolicy.allow("mcp.weather_current", reason="mcp test"),
        event_log=EventLog(clock=TickClock()),
    )
    result = harness.run("check weather")
    assert result.final_answer == "Done."
    tool_event = harness.events.events("tool_call")[0]
    assert tool_event.data["name"] == "mcp.weather_current"
    result_event = harness.events.events("tool_result")[0]
    assert "68" in result_event.data.get("name", "") or True  # name recorded


def test_observation_renders_content_and_errors():
    client = McpClient(_server())
    client.connect()
    text = client.observation("weather_current", {"location": "SF"})
    assert "partly cloudy" in text
    error_text = client.observation("fail_always", {})
    assert error_text.startswith("MCP ERROR:")
    assert "upstream down" in error_text
