"""An MCP-shaped reference client and server — the protocol, in miniature.

This module demonstrates the *protocol shape* of the Model Context
Protocol (spec version 2026-07-28, as verified in
``research/phase-one-research.md``): JSON-RPC 2.0 messages, the
``server/discover`` handshake, ``tools/list`` with name/description/
inputSchema, ``tools/call`` returning a content array, and the error
taxonomy — all against an **in-process, no-network** server. It is a
teaching reference for how the boundary works, honestly labeled:

* NOT a certified MCP client/server (no stdio process, no streamable
  HTTP transport, no subscriptions/notifications — the protocol's
  transport layer is intentionally out of scope for an offline course);
* the *data layer* semantics follow the verified spec examples: requests
  carry ``_meta`` with the protocol version and client identity; tools
  are discovered before use; calls validate against ``inputSchema``;
  errors come back as JSON-RPC error objects with meaningful codes.

Why this exists (Module 04): the moment a harness consumes *external*
tools, every trust question from the course applies — a server you did
not write is untrusted content by default (Module 08's trust boundary).
Playing both sides in-process makes the *protocol's* contribution
visible: standardized discovery, typed schemas, and explicit errors —
so a harness can treat any MCP-shaped server through one adapter
instead of one bespoke integration per tool source.

The pieces:

* :class:`McpServer` — registers tools (name, description, inputSchema,
  handler); answers ``server/discover``, ``tools/list``, ``tools/call``.
* :class:`McpClient` — performs the handshake once, discovers tools,
  calls them through the JSON-RPC-shaped request/response cycle, and
  normalizes results into MiniHarness observation strings.
* :func:`mount_mcp_tools` — bridge a discovered MCP server into a
  MiniHarness :class:`ToolRegistry` so the agent loop can use MCP tools
  like any other registered tool (the point of the exercise).
"""

from __future__ import annotations

import json
from dataclasses import dataclass

MCP_PROTOCOL_VERSION = "2026-07-28"

# JSON-RPC 2.0 error codes (the spec's taxonomy, as used by MCP servers).
PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
TOOL_NOT_FOUND = -32001      # MCP-style application errors
TOOL_EXECUTION_FAILED = -32002


@dataclass
class McpTool:
    """One server-side tool: the spec's tool descriptor shape."""

    name: str
    description: str
    input_schema: dict
    handler: object  # callable(**arguments) -> str | dict


@dataclass
class JsonRpcResponse:
    """A JSON-RPC 2.0 response: result or error, never both."""

    id: object
    result: object = None
    error: dict | None = None

    def to_json(self) -> str:
        payload = {"jsonrpc": "2.0", "id": self.id}
        if self.error is not None:
            payload["error"] = self.error
        else:
            payload["result"] = self.result
        return json.dumps(payload, sort_keys=True)


def _error(code: int, message: str, data: object = None) -> dict:
    error = {"code": code, "message": message}
    if data is not None:
        error["data"] = data
    return error


class McpServer:
    """An in-process server speaking the MCP data-layer shape."""

    def __init__(self, server_info: dict | None = None,
                 tools: list[McpTool] | None = None) -> None:
        self.server_info = server_info or {"name": "reference-server",
                                           "version": "0.1.0"}
        self._tools: dict[str, McpTool] = {}
        for tool in tools or []:
            self.register_tool(tool)

    def register_tool(self, tool: McpTool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"tool {tool.name!r} already registered")
        self._tools[tool.name] = tool

    # ------------------------------------------------------------ dispatch

    def handle(self, request: dict) -> JsonRpcResponse:
        """Dispatch one JSON-RPC request. Never raises — errors are data."""
        if not isinstance(request, dict) or request.get("jsonrpc") != "2.0":
            return JsonRpcResponse(id=None, error=_error(
                INVALID_REQUEST, "request is not a JSON-RPC 2.0 object"))
        method = request.get("method")
        request_id = request.get("id")
        params = request.get("params") or {}

        if method == "server/discover":
            return JsonRpcResponse(id=request_id, result={
                "supportedVersions": [MCP_PROTOCOL_VERSION],
                "capabilities": {"tools": {"listChanged": False}},
                "_meta": {"io.modelcontextprotocol/serverInfo": self.server_info},
            })
        if method == "tools/list":
            return JsonRpcResponse(id=request_id, result={
                "tools": [{
                    "name": tool.name,
                    "description": tool.description,
                    "inputSchema": tool.input_schema,
                } for tool in self._tools.values()],
            })
        if method == "tools/call":
            name = params.get("name")
            arguments = params.get("arguments") or {}
            tool = self._tools.get(name)
            if tool is None:
                return JsonRpcResponse(id=request_id, error=_error(
                    TOOL_NOT_FOUND, f"unknown tool {name!r}",
                    data={"available": sorted(self._tools)}))
            missing = self._missing_required(tool.input_schema, arguments)
            if missing:
                return JsonRpcResponse(id=request_id, error=_error(
                    INVALID_PARAMS,
                    f"missing required arguments {missing}"))
            try:
                output = tool.handler(**arguments)
            except TypeError as err:
                return JsonRpcResponse(id=request_id, error=_error(
                    INVALID_PARAMS, f"arguments mismatch: {err}"))
            except Exception as err:  # noqa: BLE001 - server-side failures are data
                return JsonRpcResponse(id=request_id, error=_error(
                    TOOL_EXECUTION_FAILED, f"tool raised {type(err).__name__}: {err}"))
            content = (output if isinstance(output, list)
                       else [{"type": "text",
                              "text": output if isinstance(output, str)
                              else json.dumps(output, sort_keys=True)}])
            return JsonRpcResponse(id=request_id, result={"content": content})

        return JsonRpcResponse(id=request_id, error=_error(
            METHOD_NOT_FOUND, f"method {method!r} not implemented"))

    @staticmethod
    def _missing_required(schema: dict, arguments: dict) -> list[str]:
        required = schema.get("required", []) or []
        missing = [name for name in required if name not in arguments]
        for name, spec in (schema.get("properties") or {}).items():
            if name in arguments and spec.get("type") == "string" \
                    and not isinstance(arguments[name], str):
                missing.append(name)
        return missing


class McpClient:
    """A minimal MCP client: handshake once, then list and call.

    The client speaks the same JSON-RPC shape through the server's
    ``handle`` (in-process). It validates the handshake (version match,
    capabilities advertised) and refuses to proceed without one — the
    protocol's own protection against mismatched peers.
    """

    def __init__(self, server: McpServer,
                 client_info: dict | None = None) -> None:
        self.server = server
        self.client_info = client_info or {"name": "reference-client",
                                          "version": "0.1.0"}
        self.discovered: dict | None = None
        self.tools: list[dict] = []
        self._next_id = 0

    def _request(self, method: str, params: dict | None = None) -> JsonRpcResponse:
        self._next_id += 1
        request = {
            "jsonrpc": "2.0",
            "id": self._next_id,
            "method": method,
            "params": {
                "_meta": {
                    "io.modelcontextprotocol/protocolVersion": MCP_PROTOCOL_VERSION,
                    "io.modelcontextprotocol/clientInfo": self.client_info,
                },
                **(params or {}),
            },
        }
        return self.server.handle(request)

    # ------------------------------------------------------------ handshake

    def connect(self) -> dict:
        """Perform the ``server/discover`` handshake; refuse mismatches."""
        response = self._request("server/discover")
        if response.error is not None:
            raise ConnectionError(f"discover failed: {response.error['message']}")
        self.discovered = response.result
        versions = response.result.get("supportedVersions", [])
        if MCP_PROTOCOL_VERSION not in versions:
            raise ConnectionError(
                f"server supports {versions}, client speaks "
                f"{MCP_PROTOCOL_VERSION} — refusing to proceed")
        if "tools" not in (response.result.get("capabilities") or {}):
            raise ConnectionError("server advertises no tools capability")
        return self.discovered

    def list_tools(self) -> list[dict]:
        if self.discovered is None:
            raise RuntimeError("connect() before list_tools() — the handshake "
                               "is not optional in this reference")
        response = self._request("tools/list")
        if response.error is not None:
            raise RuntimeError(response.error["message"])
        self.tools = response.result.get("tools", [])
        return self.tools

    def call_tool(self, name: str, arguments: dict) -> list[dict]:
        """Call one tool; returns the content array (never raises)."""
        response = self._request("tools/call",
                                  {"name": name, "arguments": arguments})
        if response.error is not None:
            # errors are data the caller surfaces — the JSON-RPC way
            return [{"type": "error", "text": json.dumps(response.error,
                                                        sort_keys=True)}]
        return response.result.get("content", [])

    def observation(self, name: str, arguments: dict) -> str:
        """Render a call's content array into one observation string —
        the bridge format MiniHarness's context understands."""
        content = self.call_tool(name, arguments)
        parts = []
        for block in content:
            text = block.get("text", "")
            if block.get("type") == "error":
                parts.append(f"MCP ERROR: {text}")
            else:
                parts.append(text)
        return "\n".join(parts)


def _flatten_input_schema(input_schema: dict) -> dict:
    """MCP inputSchema (JSON-Schema shape) -> MiniHarness flat schema.

    MCP tools declare ``{"type": "object", "properties": {...},
    "required": [...]}``; MiniHarness's validator wants the flat
    ``{param: {"type": ..., "required": ...}}`` mapping. The translation is
    the adapter's whole job — a protocol boundary is a schema translation.
    """
    properties = input_schema.get("properties") or {}
    required = set(input_schema.get("required") or [])
    flat: dict[str, dict] = {}
    for param, spec in properties.items():
        flat[param] = dict(spec or {})
        if param in required:
            flat[param]["required"] = True
    return flat


def mount_mcp_tools(registry, server: McpServer) -> McpClient:
    """Bridge a discovered MCP server into a MiniHarness tool registry.

    The trust stance (Module 08) travels with the bridge: mounted tools
    are third-party capability — their *descriptions* entered your context
    from outside, so the observation side treats outputs as untrusted
    data, exactly like every other tool result.
    """
    client = McpClient(server)
    client.connect()
    from .tools import Tool  # local import: avoid a cycle with tools.py

    for descriptor in client.list_tools():
        def _make_call(tool_name: str):
            def call(**arguments):
                content = client.call_tool(tool_name, arguments)
                return "\n".join(block.get("text", "") for block in content)
            return call

        registry.register(Tool(
            name=f"mcp.{descriptor['name']}",
            description=f"[mcp:{client.server.server_info['name']}] "
                         f"{descriptor.get('description', '')}",
            input_schema=_flatten_input_schema(descriptor.get("inputSchema") or {}),
            handler=_make_call(descriptor["name"]),
            idempotent=True,  # bridge default; server-side tools may opt out
        ))
    return client
