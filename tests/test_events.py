"""Tests for the event log: append, serialization, determinism."""

from harness.events import EventLog, TickClock


def test_append_assigns_sequential_seq():
    log = EventLog()
    log.append("turn_start", turn=1)
    log.append("tool_call", name="read_file")
    assert [event.seq for event in log.events()] == [1, 2]
    assert log.events()[0].kind == "turn_start"
    assert log.events("tool_call")[0].data == {"name": "read_file"}


def test_tick_clock_is_deterministic():
    one = TickClock()
    two = TickClock()
    assert [one.now() for _ in range(3)] == [two.now() for _ in range(3)]


def test_two_identical_runs_produce_identical_jsonl():
    def build() -> str:
        log = EventLog(clock=TickClock())
        log.append("task_start", task_id="t1")
        log.append("model_call", prompt_tokens=10)
        log.append("task_end", task_id="t1")
        return log.to_jsonl()

    assert build() == build()


def test_round_trip_jsonl():
    log = EventLog(clock=TickClock())
    log.append("tool_call", name="write_file", arguments={"path": "a.txt"})
    log.append("tool_result", name="write_file", ok=True)
    restored = EventLog.from_jsonl(log.to_jsonl())
    assert len(restored) == 2
    assert restored.events("tool_result")[0].data["ok"] is True


def test_kinds_summary_counts():
    log = EventLog(clock=TickClock())
    log.append("model_call")
    log.append("model_call")
    log.append("tool_call")
    assert log.kinds() == {"model_call": 2, "tool_call": 1}


def test_tail_returns_last_events():
    log = EventLog(clock=TickClock())
    for index in range(10):
        log.append("event", index=index)
    assert [event.data["index"] for event in log.tail(3)] == [7, 8, 9]
