"""Lab 02 reference solution: typed tools with schema validation."""

from __future__ import annotations

import json

_TYPES = {"str": str, "int": int, "bool": bool, "float": float, "list": list, "dict": dict}


def validate(schema: dict[str, dict], arguments: dict) -> list[str]:
    """Return actionable problems (empty list = valid)."""
    problems: list[str] = []
    if not isinstance(arguments, dict):
        return [f"arguments must be an object, got {type(arguments).__name__}"]
    for param, spec in schema.items():
        value = arguments.get(param)
        if value is None:
            if spec.get("required"):
                problems.append(f"missing required parameter '{param}'")
            continue
        expected = spec.get("type", "str")
        python_type = _TYPES.get(expected)
        if python_type and not isinstance(value, python_type):
            problems.append(
                f"parameter '{param}' must be {expected}, got {type(value).__name__} (value: {str(value)[:50]!r})"
            )
    for param in arguments:
        if param not in schema:
            problems.append(f"unknown parameter '{param}' — allowed: {sorted(schema)}")
    return problems


def normalize(value):
    """Make any handler output safe to place in a context."""
    try:
        json.dumps(value)
        return value
    except (TypeError, ValueError):
        return str(value)


def execute(tools: dict, name: str, arguments: dict | None) -> dict:
    """Run the gauntlet: resolve -> validate -> execute -> normalize."""
    tool = tools.get(name)
    if tool is None:
        return {"ok": False, "error": f"unknown tool '{name}' — available: {sorted(tools)}"}
    arguments = arguments or {}
    problems = validate(tool["schema"], arguments)
    if problems:
        return {"ok": False, "error": "; ".join(problems)}
    try:
        return {"ok": True, "output": normalize(tool["handler"](**arguments))}
    except Exception as err:  # noqa: BLE001 - errors are structured results
        return {"ok": False, "error": f"{type(err).__name__}: {err}"}


def define_tool(name: str, description: str, schema: dict[str, dict], handler) -> dict:
    return {"name": name, "description": description, "schema": schema, "handler": handler}


# --- The break-step conversion: dangerous generic tool -> typed tools ---

DANGEROUS_TOOL = define_tool(
    name="run_report_job",
    description="Runs a report job command.",
    schema={"command": {"type": "str", "required": True}},
    handler=lambda command: {"ran": command},
)

SAFE_TOOLS = {
    "run_report": define_tool(
        name="run_report",
        description="Run a report of a kind over the last N days.",
        schema={
            "kind": {"type": "str", "required": True},
            "days": {"type": "int", "required": True},
        },
        handler=lambda kind, days: {"report": kind, "days": days},
    ),
    "email": define_tool(
        name="email",
        description="Send an email.",
        schema={
            "to": {"type": "str", "required": True},
            "subject": {"type": "str", "required": True},
        },
        handler=lambda to, subject: {"sent_to": to},
    ),
}
