"""One tool call, start to finish: validate, gate, guard, execute, record.

The loop hands every model tool call to :class:`CallRunner`, which owns the
three checks that stand between a model's request and a handler:

1. *Is this a real capability with valid arguments?* An unknown tool or a
   non-object argument list becomes an observation for the model. Nothing is
   executed and no policy is consulted — there is nothing to permit.
2. *Does the permission policy allow it?* Deny by default (ADR-004).
3. *Did this side effect already happen?* A completed non-idempotent call is
   not repeated, and an interrupted one stays refused until it is settled
   (:mod:`harness.recovery`).

Whatever happens, the call ends as a :class:`ToolCallRecord` plus one event
that closes the ``tool_call`` event (``tool_result``, ``tool_error``,
``permission_denied``, ``duplicate_suppressed`` or ``retry_refused``), each
tagged with the sequence number of the call it closes.

Each attempt is waited for for ``timeout`` seconds. A call that runs longer
is *abandoned, not stopped* (:mod:`harness.timeouts`): its thread keeps
running, so for a non-idempotent tool the outcome is unknown. Such a call
is recorded as ``outcome_unknown`` and the same call is refused until
``resolve_pending_operation()`` settles it.
"""

from __future__ import annotations

from .permissions import enforce
from .providers import ToolCall
from .recovery import RunRecovery, operation_signature
from .tools import ToolCallRecord, ToolRegistry


class CallRunner:
    """Executes one call against a registry under a policy and recovery state."""

    def __init__(self, registry: ToolRegistry, policy, approvals, retry, context,
                 events, recovery: RunRecovery, timeout: float | None = None) -> None:
        self.registry = registry
        self.policy = policy
        self.approvals = approvals
        self.retry = retry
        self.context = context
        self.events = events
        self.recovery = recovery
        self.timeout = timeout  # seconds to wait per attempt; None for no limit

    def execute(self, call: ToolCall) -> ToolCallRecord:
        """Run one tool call through every check. Never raises."""
        arguments = call.arguments if isinstance(call.arguments, dict) else {}
        tool = self.registry.get(call.name)
        # ``idempotent`` in the event lets a later session tell which unfinished
        # calls may be repeated safely (harness.recovery).
        call_event = self.events.append("tool_call", name=call.name, arguments=call.arguments,
                                        idempotent=bool(tool and tool.idempotent))
        if tool is None:
            return self._record_tool_error(
                call, call_event.seq,
                f"unknown tool '{call.name}' — available: {self.registry.names()}", attempts=0)
        if not isinstance(call.arguments, dict):
            return self._record_tool_error(
                call, call_event.seq,
                f"arguments must be an object, got {type(call.arguments).__name__}", attempts=0)

        decision = enforce(self.policy, self.approvals, call.name, arguments)
        if not decision.allowed:
            self.events.append("permission_denied", tool=call.name, reason=decision.reason,
                               call_seq=call_event.seq)
            self.context.add_tool_result(call.name, f"TOOL DENIED: {decision.reason}")
            return ToolCallRecord(call.id, call.name, call.arguments, ok=False,
                                  rendered="", extra={"denied": True})

        guard = self.recovery.guard(call.name, arguments, bool(tool.idempotent))
        if guard:
            return self._refuse_repeat(call, call_event.seq, arguments, guard)

        outcome = self.retry.with_retries(
            lambda name=call.name, args=arguments: self.registry.execute(name, args),
            idempotent=bool(tool.idempotent), timeout=self.timeout,
        )
        if outcome.ok and bool(outcome.result.ok):
            rendered = outcome.result.render()
            self.context.add_tool_result(call.name, rendered)
            self.events.append("tool_result", name=call.name, ok=True, call_seq=call_event.seq)
            self.recovery.note_completed(call.name, arguments, bool(tool.idempotent))
            return ToolCallRecord(call.id, call.name, call.arguments, ok=True, rendered=rendered)
        error = str(outcome.result.error) if outcome.ok else str(outcome.error)
        if outcome.outcome_unknown:
            # The call was abandoned, not stopped: its effect may still land,
            # so the same call may not be repeated until someone settles it.
            self.recovery.refuse(operation_signature(call.name, arguments))
            error += ("; check whether its effect already happened — resolve_pending_operation() "
                      "settles it before the call may be repeated")
        return self._record_tool_error(call, call_event.seq, error, attempts=outcome.attempts,
                                       outcome_unknown=outcome.outcome_unknown)

    def _refuse_repeat(self, call: ToolCall, call_seq: int, arguments: dict,
                       guard: str) -> ToolCallRecord:
        """Do not replay a side effect that already happened (or may have)."""
        signature = operation_signature(call.name, arguments)
        if guard == "duplicate":
            observation = (f"TOOL SKIPPED: this exact {call.name} call already completed in an "
                           "earlier session; repeating it would duplicate its side effect")
            self.events.append("duplicate_suppressed", name=call.name, signature=signature,
                               call_seq=call_seq)
            ok, extra = True, {"suppressed": True}
        else:
            self.recovery.refuse(signature)
            observation = (f"TOOL REFUSED: an earlier attempt at this {call.name} call was "
                           "interrupted and its outcome is unknown. Check whether its effect "
                           "already happened; resolve_pending_operation() settles it")
            self.events.append("retry_refused", name=call.name, signature=signature,
                               call_seq=call_seq)
            ok, extra = False, {"refused": True}
        self.context.add_tool_result(call.name, observation)
        return ToolCallRecord(call.id, call.name, call.arguments, ok=ok, rendered=observation,
                              extra=extra)

    def _record_tool_error(self, call: ToolCall, call_seq: int, error: str, attempts: int,
                           outcome_unknown: bool = False) -> ToolCallRecord:
        self.context.add_tool_result(call.name, f"TOOL ERROR: {error}")
        unknown = {"outcome_unknown": True,
                   "signature": operation_signature(call.name, call.arguments)} if outcome_unknown else {}
        self.events.append("tool_error", name=call.name, error=error, attempts=attempts,
                           call_seq=call_seq, **unknown)
        extra = {"unknown_outcome": True} if outcome_unknown else {}
        return ToolCallRecord(call.id, call.name, call.arguments, ok=False, rendered=str(error),
                              extra=extra)
