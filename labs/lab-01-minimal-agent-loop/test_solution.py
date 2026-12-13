"""Lab 01 tests: the minimal loop, exercised end to end."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "solution"))
from solution import run  # noqa: E402

TOOLS = {
    "write_file": lambda args: f"wrote {args['path']}",
    "read_file": lambda args: "content of " + args["path"],
}


def scripted(responses):
    queue = list(responses)

    def next_response():
        if not queue:
            queue.extend(responses)
        return queue.pop(0)

    return next_response


def test_happy_path_two_tools_then_answer():
    model = scripted([
        {"tool_calls": [{"name": "write_file", "arguments": {"path": "a.txt"}}]},
        {"tool_calls": [{"name": "read_file", "arguments": {"path": "a.txt"}}]},
        {"text": "done"},
    ])
    status, answer, trace = run(model, tools=TOOLS, max_turns=8)
    assert status == "completed"
    assert answer == "done"
    assert trace.turns == 3
    assert [name for name, _ in trace.tool_calls] == ["write_file", "read_file"]


def test_unknown_tool_is_an_observation_not_a_crash():
    model = scripted([
        {"tool_calls": [{"name": "ghost_tool", "arguments": {}}]},
        {"text": "recovered"},
    ])
    status, answer, trace = run(model, tools=TOOLS, max_turns=4)
    assert status == "completed"
    assert answer == "recovered"
    tool_results = [event for event in trace.events if event[0] == "tool_result"]
    assert tool_results[0][1]["name"] == "ghost_tool"
    assert "unknown tool" in tool_results[0][1]["observation"]


def test_handler_exceptions_become_observations():
    tools = {"boom": lambda args: 1 // 0}
    model = scripted([
        {"tool_calls": [{"name": "boom", "arguments": {}}]},
        {"text": "moved on"},
    ])
    status, _, trace = run(model, tools=tools, max_turns=4)
    assert status == "completed"
    assert any("ZeroDivisionError" in str(event) for event in trace.events)


def test_turn_budget_exhaustion():
    # Varying arguments so the loop-guard does not fire first:
    counter = {"n": 0}

    def varying_calls():
        counter["n"] += 1
        return {"tool_calls": [{"name": "read_file",
                                "arguments": {"path": f"file-{counter['n']}"}}]}

    status, answer, trace = run(varying_calls, tools=TOOLS, max_turns=3)
    assert status == "failed: budget"
    assert trace.turns == 3


def test_break_step_verification_rule_rejects_the_liar():
    liar = scripted([{"text": "Done! report.txt is written."}])

    def acceptance(trace):
        return any(name == "write_file" for name, _ in trace.tool_calls)

    status, answer, trace = run(liar, tools=TOOLS, max_turns=4, acceptance=acceptance)
    assert status == "failed: verification"
    assert answer.startswith("Done!")  # the claim is returned, not believed


def test_break_step_verification_rule_accepts_the_honest_agent():
    honest = scripted([
        {"tool_calls": [{"name": "write_file", "arguments": {"path": "r.txt"}}]},
        {"text": "written"},
    ])

    def acceptance(trace):
        return any(name == "write_file" for name, _ in trace.tool_calls)

    status, _, _ = run(honest, tools=TOOLS, max_turns=4, acceptance=acceptance)
    assert status == "completed"


def test_failure_injection_loop_detection():
    thrashing = scripted([{"tool_calls": [{"name": "read_file",
                                           "arguments": {"path": "missing.txt"}}]}])
    status, answer, trace = run(thrashing, tools=TOOLS, max_turns=50)
    assert status == "failed: loop detected"
    assert trace.turns <= 4  # caught fast, not at the budget


def test_events_record_every_step():
    model = scripted([
        {"tool_calls": [{"name": "write_file", "arguments": {"path": "a"}}]},
        {"text": "fin"},
    ])
    _, _, trace = run(model, tools=TOOLS, max_turns=4)
    kinds = [kind for kind, _ in trace.events]
    assert kinds == ["turn_start", "tool_call", "tool_result", "turn_start", "final_answer"]
