"""Tests for the typed tool layer: schemas, validation, normalization."""

import pytest

from harness.tools import (
    SchemaError,
    Tool,
    ToolExecutionError,
    ToolRegistry,
    validate_arguments,
)


def make_tool(handler=None):
    return Tool(
        name="greet",
        description="Greet a person.",
        input_schema={
            "name": {"type": "string", "required": True},
            "times": {"type": "int", "required": False},
        },
        handler=handler or (lambda name, times=1: (f"hello {name} " * times).strip()),
    )


def test_register_and_describe():
    registry = ToolRegistry()
    registry.register(make_tool())
    described = registry.describe_all()
    assert described[0]["function"]["name"] == "greet"
    assert described[0]["function"]["parameters"]["properties"]["name"]["type"] == "string"


def test_duplicate_registration_rejected():
    registry = ToolRegistry()
    registry.register(make_tool())
    with pytest.raises(ValueError):
        registry.register(make_tool())


def test_execute_happy_path():
    registry = ToolRegistry()
    registry.register(make_tool())
    result = registry.execute("greet", {"name": "ada"})
    assert result.ok
    assert "ada" in result.render()


def test_execute_missing_required_parameter():
    registry = ToolRegistry()
    registry.register(make_tool())
    result = registry.execute("greet", {})
    assert not result.ok
    assert "missing required parameter 'name'" in result.error


def test_execute_type_mismatch():
    registry = ToolRegistry()
    registry.register(make_tool())
    result = registry.execute("greet", {"name": "ada", "times": "three"})
    assert not result.ok
    assert "must be int" in result.error


def test_execute_unknown_parameter():
    registry = ToolRegistry()
    registry.register(make_tool())
    result = registry.execute("greet", {"name": "ada", "bonus": 1})
    assert not result.ok
    assert "unknown parameter 'bonus'" in result.error


def test_execute_unknown_tool():
    registry = ToolRegistry()
    result = registry.execute("nope", {})
    assert not result.ok
    assert "unknown tool" in result.error


def test_handler_exceptions_raise_for_retry_layer():
    """Handler failures raise ToolExecutionError so the retry gauntlet can act;
    the agent loop converts the final failure into an observation."""

    def broken(**kwargs):
        raise KeyError("missing key")

    registry = ToolRegistry()
    registry.register(Tool("broken", "always fails", {}, broken))
    with pytest.raises(ToolExecutionError) as excinfo:
        registry.execute("broken", {})
    assert "KeyError" in str(excinfo.value)


def test_permanent_failures_still_return_error_results():
    """Unknown tool and schema failures are permanent: no raise, no retry."""
    registry = ToolRegistry()
    registry.register(make_tool())
    assert not registry.execute("ghost_tool", {}).ok
    assert not registry.execute("greet", {"name": 123}).ok


def test_results_are_json_safe():
    class NotSerializable:
        pass

    registry = ToolRegistry()
    registry.register(Tool("weird", "returns an object", {}, lambda: NotSerializable()))
    result = registry.execute("weird", {})
    assert result.ok
    assert isinstance(result.render(), str)  # normalized, never crashes context assembly


def test_validate_arguments_flags_everything():
    problems = validate_arguments(
        {"a": {"type": "int", "required": True}, "b": {"type": "string"}},
        {"a": "nope", "c": 1},
    )
    assert len(problems) == 2
    assert any("must be int" in problem for problem in problems)
    assert any("unknown parameter 'c'" in problem for problem in problems)


def test_validate_arguments_flags_missing_required():
    problems = validate_arguments(
        {"a": {"type": "int", "required": True}}, {},
    )
    assert problems == ["missing required parameter 'a'"]


def test_schema_error_exists_for_future_strict_mode():
    assert issubclass(SchemaError, ValueError)
