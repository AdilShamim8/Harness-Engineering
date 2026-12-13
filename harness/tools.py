"""Typed tools: schemas, validation, normalization.

Tools are the agent's hands. Every tool declares an input schema; the
registry validates arguments *before* the handler runs and normalizes
results before they enter context. Invalid calls fail fast with messages
the model can act on — deterministic feedback (Module 04).
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

# JSON-schema-lite subset: {"param": {"type": "string", "description": "...", "required": true}}
_TYPES = {"str": str, "string": str, "int": int, "integer": int, "float": float,
          "number": (int, float), "bool": bool, "boolean": bool, "list": list, "dict": dict}


class ToolResult:
    """Normalized tool output. ``error`` is set on failure; ``output`` is JSON-safe."""

    def __init__(self, output: Any = None, error: str | None = None) -> None:
        self.output = self._normalize(output)
        self.error = error

    @staticmethod
    def _normalize(value: Any) -> Any:
        try:
            json.dumps(value)
            return value
        except (TypeError, ValueError):
            return str(value)  # last resort: stringify so context assembly never crashes

    @property
    def ok(self) -> bool:
        return self.error is None

    def render(self) -> str:
        """Text form that enters the agent's context."""
        if self.error is not None:
            return f"TOOL ERROR: {self.error}"
        if isinstance(self.output, str):
            return self.output
        return json.dumps(self.output, ensure_ascii=False, sort_keys=True)


class Tool:
    """A named, schema-validated capability."""

    def __init__(self, name: str, description: str, input_schema: dict[str, dict],
                 handler: Callable[[dict], Any], *, idempotent: bool = True,
                 risky: bool = False) -> None:
        self.name = name
        self.description = description
        self.input_schema = input_schema
        self.handler = handler
        self.idempotent = idempotent  # safe to retry on timeout (Module 07)
        self.risky = risky  # should default to approval-gated (Module 08)

    def describe(self) -> dict:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": {"type": "object", "properties": self.input_schema},
            },
        }


class SchemaError(ValueError):
    """Tool arguments failed schema validation. Message is model-actionable."""


def validate_arguments(schema: dict[str, dict], arguments: dict) -> list[str]:
    """Return a list of human/model-readable problems (empty = valid)."""
    problems: list[str] = []
    if not isinstance(arguments, dict):
        return [f"arguments must be an object, got {type(arguments).__name__}"]
    for param, spec in schema.items():
        value = arguments.get(param)
        if value is None:
            if spec.get("required"):
                problems.append(f"missing required parameter '{param}'")
            continue
        expected = spec.get("type", "string")
        python_type = _TYPES.get(expected)
        if python_type and not isinstance(value, python_type):
            problems.append(
                f"parameter '{param}' must be {expected}, got {type(value).__name__} "
                f"(value: {str(value)[:50]!r})"
            )
    for param in arguments:
        if param not in schema:
            problems.append(f"unknown parameter '{param}' — allowed: {sorted(schema)}")
    return problems


class ToolExecutionError(RuntimeError):
    """A tool handler raised while executing.

    Raised (instead of returning an error result) so the retry gauntlet
    can do its job: transient failures get retried when the tool is
    idempotent; the loop converts the final failure into an observation.
    Schema and unknown-tool failures are *permanent* — they return an
    error ToolResult without raising, because retrying them is pointless.
    """

    def __init__(self, message: str) -> None:
        super().__init__(message)


class ToolRegistry:
    """Registry + validation + execution. Handlers raise; we normalize."""

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> Tool:
        if tool.name in self._tools:
            raise ValueError(f"tool '{tool.name}' already registered")
        self._tools[tool.name] = tool
        return tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def names(self) -> list[str]:
        return sorted(self._tools)

    def describe_all(self) -> list[dict]:
        return [self._tools[name].describe() for name in sorted(self._tools)]

    def execute(self, name: str, arguments: dict | None) -> ToolResult:
        tool = self._tools.get(name)
        if tool is None:
            return ToolResult(error=f"unknown tool '{name}' — available: {self.names()}")
        arguments = arguments or {}
        problems = validate_arguments(tool.input_schema, arguments)
        if problems:
            return ToolResult(error="; ".join(problems))
        try:
            return ToolResult(output=tool.handler(**arguments))
        except Exception as err:  # noqa: BLE001 - raised for the retry layer
            raise ToolExecutionError(f"{type(err).__name__}: {err}") from err


@dataclass
class ToolCallRecord:
    """What the loop actually executed (audit trail for the event log)."""

    id: str
    name: str
    arguments: dict
    ok: bool
    rendered: str = ""
    extra: dict = field(default_factory=dict)
