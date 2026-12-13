"""Lab 04 tests: budgets, truncation, ledger-preserving compaction."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "solution"))
from context import Budget, Context, tokens  # noqa: E402


def test_oversized_tool_results_truncated_with_marker():
    context = Context(budget=Budget(tool_results=10))
    context.add_tool_result("read_file", "x" * 4000)
    content = context.history[-1]["content"]
    assert "truncated" in content
    assert tokens(content) <= 12
    assert context.truncated_results == 1


def test_assembly_prefers_newest_history():
    context = Context(budget=Budget(history=30))
    for index in range(10):
        context.add_user(f"message {index} " + "y" * 40)
    messages = context.messages()
    kept = [m for m in messages if m["role"] == "user"]
    assert len(kept) < 10
    assert "message 9" in kept[-1]["content"]


def test_compact_truncate_drops_oldest():
    context = Context()
    for index in range(10):
        context.add_user(f"msg {index}")
    record = context.compact(strategy="truncate", keep_last=3)
    assert record["dropped"] == 7
    assert len(context.history) == 4  # 3 kept + 1 marker


def test_compact_summarizes_with_action_ledger():
    context = Context()
    for index in range(6):
        context.add_tool_result(f"tool_{index}", f"result {index} of the analysis. details.")
    record = context.compact(strategy="summarize", keep_last=2)
    summary = context.history[0]["content"]
    assert "Tool calls already made" in summary
    ledger_sentence = summary.split(". ")[0]
    assert "tool_0" in ledger_sentence and "tool_3" in ledger_sentence  # dropped calls listed
    assert "tool_4" not in ledger_sentence and "tool_5" not in ledger_sentence  # kept, not dropped
    assert "Do not repeat" in summary


def test_compaction_is_idempotent_marker_preserved():
    context = Context()
    for index in range(8):
        context.add_tool_result(f"tool_{index}", f"result {index}.")
    context.compact(keep_last=2)
    first_summary = context.history[0]["content"]
    for index in range(4):  # new work arrives, compact again
        context.add_tool_result(f"tool_new_{index}", "new work.")
    context.compact(keep_last=2)
    markers = [m for m in context.history if str(m.get("content", "")).startswith("[compacted history]")]
    assert len(markers) >= 1
    # the ORIGINAL ledger (tool_0) survives across compactions in some marker:
    assert any("tool_0" in m["content"] for m in markers)


def test_short_history_needs_no_compaction():
    context = Context()
    context.add_user("one")
    assert context.compact(keep_last=4) == {"dropped": 0}


def test_budget_sizing_is_consistent():
    context = Context(system_prompt="s" * 40, budget=Budget(system=50, history=50))
    assert tokens("s" * 40) <= 50
    stats = context.stats()
    assert stats["assembled_tokens"] > 0


def test_determinism_identical_runs_assemble_identically():
    def build():
        context = Context(budget=Budget(history=60))
        for index in range(12):
            context.add_tool_result("read_file", f"content {index} " + "z" * 100)
        context.compact(strategy="summarize", keep_last=3)
        return [str(m) for m in context.messages()]

    assert build() == build()
