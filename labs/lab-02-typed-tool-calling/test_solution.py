"""Lab 02 tests: schema validation, normalization, and the typed-tool conversion."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "solution"))
from typed_tools import DANGEROUS_TOOL, SAFE_TOOLS, execute, normalize, validate  # noqa: E402

TOOLS = {
    "run_report": SAFE_TOOLS["run_report"],
    "email": SAFE_TOOLS["email"],
    "boom": {"name": "boom", "description": "crashes",
             "schema": {"x": {"type": "int", "required": True}},
             "handler": lambda x: 1 // 0},
    "weird": {"name": "weird", "description": "unserializable",
              "schema": {}, "handler": lambda: object()},
}


def test_validate_catches_wrong_type_with_actionable_message():
    problems = validate({"days": {"type": "int", "required": True}}, {"days": "many"})
    assert problems == ["parameter 'days' must be int, got str (value: 'many')"]


def test_validate_catches_missing_required():
    problems = validate({"kind": {"type": "str", "required": True}}, {})
    assert problems == ["missing required parameter 'kind'"]


def test_validate_catches_unknown_parameter():
    problems = validate({"kind": {"type": "str", "required": True}},
                        {"kind": "sales", "bonus": 1})
    assert any("unknown parameter 'bonus'" in problem for problem in problems)


def test_validate_accepts_valid_arguments():
    assert validate({"kind": {"type": "str", "required": True}}, {"kind": "sales"}) == []


def test_execute_runs_the_handler():
    result = execute(TOOLS, "run_report", {"kind": "sales", "days": 7})
    assert result == {"ok": True, "output": {"report": "sales", "days": 7}}


def test_schema_failure_returns_error_result_without_running():
    result = execute(TOOLS, "run_report", {"kind": "sales", "days": "many"})
    assert result["ok"] is False
    assert "must be int" in result["error"]


def test_unknown_tool_returns_available_list():
    result = execute(TOOLS, "ghost", {})
    assert result["ok"] is False
    assert "available" in result["error"] and "run_report" in result["error"]


def test_handler_crash_is_a_structured_error_result():
    result = execute(TOOLS, "boom", {"x": 1})
    assert result["ok"] is False
    assert "ZeroDivisionError" in result["error"]


def test_non_serializable_output_is_normalized():
    result = execute(TOOLS, "weird", {})
    assert result["ok"] is True
    assert isinstance(result["output"], str)  # normalized, never crashes assembly


def test_break_step_injection_cannot_be_expressed_by_typed_tools():
    # The generic tool "runs" any command string - including this one:
    injection = {"command": "run; rm -rf /"}
    dangerous = execute({"run_report_job": DANGEROUS_TOOL}, "run_report_job", injection)
    assert dangerous["ok"] is True  # the danger: it accepted anything

    # The typed tools cannot even express the injection:
    result = execute(TOOLS, "run_report", {"command": "run; rm -rf /"})
    assert result["ok"] is False  # 'command' is not a parameter; 'days' missing
    assert "missing required parameter 'days'" in result["error"]
    assert "unknown parameter 'command'" in result["error"]


def test_normalize_leaves_json_values_untouched():
    assert normalize({"a": [1, 2]}) == {"a": [1, 2]}
