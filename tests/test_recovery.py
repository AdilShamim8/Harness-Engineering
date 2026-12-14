"""Tests for recovery state derived from the event log."""

from harness.events import EventLog, TickClock
from harness.recovery import RunRecovery, operation_signature


def log_of(*events) -> EventLog:
    log = EventLog(clock=TickClock())
    for kind, data in events:
        log.append(kind, **data)
    return log


def test_completed_non_idempotent_calls_are_collected():
    log = log_of(
        ("tool_call", {"name": "send_email", "arguments": {"to": "a"}, "idempotent": False}),
        ("tool_result", {"name": "send_email", "ok": True, "call_seq": 1}),
        ("tool_call", {"name": "read_file", "arguments": {}, "idempotent": True}),
        ("tool_result", {"name": "read_file", "ok": True, "call_seq": 3}),
    )
    state = RunRecovery.from_events(log.events())
    assert [call["name"] for call in state.completed] == ["send_email"]
    assert state.tool_calls == [{"name": "send_email", "ok": True}, {"name": "read_file", "ok": True}]
    assert state.pending is None


def test_unterminated_call_is_pending_and_its_turn_is_not_completed():
    log = log_of(
        ("turn_start", {"turn": 1}),
        ("tool_call", {"name": "send_email", "arguments": {"to": "a"}, "idempotent": False}),
        ("tool_result", {"name": "send_email", "ok": True, "call_seq": 2}),
        ("turn_end", {"turn": 1}),
        ("turn_start", {"turn": 2}),
        ("tool_call", {"name": "send_email", "arguments": {"to": "b"}, "idempotent": False}),
        ("interrupted", {"after_turns": 1, "during": "send_email"}),
    )
    state = RunRecovery.from_events(log.events())
    assert state.turns_completed == 1
    assert state.pending["arguments"] == {"to": "b"}
    state.seed_refusal()
    assert state.guard("send_email", {"to": "b"}, False) == "unknown_outcome"
    assert state.guard("send_email", {"to": "c"}, False) == ""  # a different call is fine


def test_guard_suppresses_an_exact_repeat_of_a_completed_side_effect():
    log = log_of(
        ("tool_call", {"name": "send_email", "arguments": {"to": "a"}, "idempotent": False}),
        ("tool_result", {"name": "send_email", "ok": True, "call_seq": 1}),
    )
    state = RunRecovery.from_events(log.events())
    assert state.guard("send_email", {"to": "a"}, False) == "duplicate"
    assert state.guard("send_email", {"to": "a"}, True) == ""  # idempotent calls may repeat
    assert state.guard("send_email", {"to": "other"}, False) == ""


def test_failed_and_denied_calls_do_not_count_as_completed():
    log = log_of(
        ("tool_call", {"name": "send_email", "arguments": {}, "idempotent": False}),
        ("tool_error", {"name": "send_email", "error": "boom", "call_seq": 1}),
        ("tool_call", {"name": "send_email", "arguments": {"to": "a"}, "idempotent": False}),
        ("permission_denied", {"tool": "send_email", "reason": "no", "call_seq": 3}),
    )
    state = RunRecovery.from_events(log.events())
    assert state.completed == []
    assert state.tool_calls == [{"name": "send_email", "ok": False}, {"name": "send_email", "ok": False}]


def test_legacy_logs_without_call_seq_and_turn_end_still_pair():
    log = log_of(
        ("turn_start", {"turn": 1}),
        ("tool_call", {"name": "write_file", "arguments": {"path": "a"}, "ok": True}),
        ("tool_result", {"name": "write_file", "ok": True}),
        ("interrupted", {"after_turns": 1}),
    )
    state = RunRecovery.from_events(log.events())
    assert state.turns_completed == 1
    assert state.tool_calls == [{"name": "write_file", "ok": True}]


def test_a_resumed_run_continues_the_checkpoint_state():
    base = RunRecovery(turns_completed=2, tool_calls=[{"name": "read_file", "ok": True}],
                       refused={"sig-pending"})
    log = log_of(
        ("turn_start", {"turn": 1}),
        ("tool_call", {"name": "send_email", "arguments": {"to": "a"}, "idempotent": False}),
        ("retry_refused", {"name": "send_email", "signature": "sig-pending", "call_seq": 2}),
        ("pending_resolved", {"name": "send_email", "signature": "sig-pending", "completed": False}),
        ("turn_end", {"turn": 1}),
    )
    state = RunRecovery.from_events(log.events(), base=base)
    assert state.turns_completed == 3  # two before the checkpoint, one after
    assert len(state.tool_calls) == 2
    assert state.refused == set()


def test_resolving_as_completed_makes_a_retry_a_duplicate():
    signature = operation_signature("send_email", {"to": "a"})
    pending = {"name": "send_email", "arguments": {"to": "a"}, "idempotent": False,
               "signature": signature}

    happened = RunRecovery(pending=pending)
    happened.seed_refusal()
    happened.resolve(signature, completed=True)
    assert happened.guard("send_email", {"to": "a"}, False) == "duplicate"

    never_ran = RunRecovery(pending=dict(pending))
    never_ran.seed_refusal()
    never_ran.resolve(signature, completed=False)
    assert never_ran.guard("send_email", {"to": "a"}, False) == ""


def test_signature_is_order_independent_and_unambiguous():
    assert operation_signature("t", {"b": 1, "a": 2}) == operation_signature("t", {"a": 2, "b": 1})
    assert operation_signature("t", {"a": "1"}) != operation_signature("t", {"a": 1})
    assert operation_signature("t", {"a": {"x": 1}}) != operation_signature("t", {"a": "x"})


def test_from_events_does_not_mutate_its_base():
    base = RunRecovery(turns_completed=1, completed=[{"signature": "s"}], refused={"r"})
    RunRecovery.from_events(log_of(("tool_call", {"name": "x", "arguments": {}})).events(), base=base)
    assert base.tool_calls == [] and base.turns_completed == 1 and base.refused == {"r"}
