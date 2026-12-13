"""Tests for context management: budgets, truncation, compaction."""

from harness.context import ContextBudget, ContextManager, ContextStats


def test_messages_assemble_system_then_history():
    manager = ContextManager(system_prompt="be reliable")
    manager.add_user("do the task")
    manager.add_tool_result("list_files", "a.txt, b.txt")
    messages = manager.messages()
    assert messages[0] == {"role": "system", "content": "be reliable"}
    assert [message["role"] for message in messages[1:]] == ["user", "tool"]


def test_budget_drops_oldest_history_first():
    manager = ContextManager(system_prompt="s", budget=ContextBudget(history=30))
    for index in range(10):
        manager.add_user(f"message number {index} " + "x" * 50)
    messages = manager.messages()
    kept = [message for message in messages if message["role"] == "user"]
    assert len(kept) < 10
    assert "message number 9" in kept[-1]["content"]  # newest kept


def test_tool_results_are_truncated_to_budget():
    manager = ContextManager(budget=ContextBudget(tool_results=10))
    manager.add_tool_result("big_tool", "y" * 4000)
    content = manager.history[-1]["content"]
    assert "truncated" in content
    assert len(content) < 400


def test_compact_truncate_keeps_last_n():
    manager = ContextManager()
    for index in range(10):
        manager.add_user(f"msg {index}")
    record = manager.compact(strategy="truncate", keep_last=3)
    assert record["dropped"] == 7
    assert len(manager.history) == 3
    assert manager.compactions == 1


def test_compact_summarize_leaves_a_summary():
    manager = ContextManager()
    for index in range(8):
        manager.add_user(f"step {index} of the migration. details follow.")
    record = manager.compact(strategy="summarize", keep_last=2)
    assert record["dropped"] == 6
    assert "compacted" in manager.history[0]["content"] or "messages compacted" in record["summary"]


def test_compact_is_noop_when_short():
    manager = ContextManager()
    manager.add_user("one")
    record = manager.compact(strategy="summarize", keep_last=4)
    assert record["dropped"] == 0


def test_scratch_appears_when_set():
    manager = ContextManager()
    assembled = manager.messages()
    assert len(assembled) == 1  # system only
    manager.set_scratch("remember: tests first")
    assembled = manager.messages()
    assert any("scratchpad" in str(message.get("content")) for message in assembled)


def test_context_stats_reports_usage():
    manager = ContextManager()
    manager.add_user("hello")
    manager.add_tool_result("t", "result")
    stats = ContextStats.from_manager(manager, manager.messages())
    assert stats.messages_kept >= 2
    assert stats.tool_results == 1
    assert stats.assembled_tokens > 0
