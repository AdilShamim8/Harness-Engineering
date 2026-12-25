"""The agent execution loop — where every subsystem meets.

One turn: assemble context under budget → call model → parse tool calls →
run each call (:mod:`harness.calls`) → append observations → record events
→ check budgets → repeat until final answer, turn limit, deadline or
interruption. With a TaskSpec, nothing is "done" until the verification
engine says so.

Three defaults are safety properties rather than conveniences:

* **Deny by default.** A loop built without a policy allows no tool call
  (ADR-004). A baseline that really wants every tool must say so in code
  with ``allow_all("reason")``.
* **Invalid calls never reach a handler.** Unknown tools and malformed
  arguments become observations for the model — not exceptions, and not
  policy questions.
* **An outcome is not a success.** :attr:`RunResult.outcome` separates
  what the agent *claimed* from what was *verified*, and names every other
  way a run can stop: budgets, deadline, model error, interruption.

A run can be checkpointed and continued later without losing the task,
its acceptance criteria, the remaining budget or the record of which side
effects already happened (:mod:`harness.resume`).

Two different deadlines apply to a run, and they do different things.
``deadline_seconds`` is cooperative: it is checked between calls. The
per-call ``tool_timeout`` stops the *waiting* for a tool call that hangs,
but abandons the thread running it rather than stopping it
(:mod:`harness.timeouts`).
"""

from __future__ import annotations

from .accounting import Ledger
from .calls import CallRunner
from .checkpoints import Checkpoint
from .context import ContextBudget, ContextManager, compact_if_crowded
from .events import EventLog, TickClock
from .permissions import PermissionPolicy
from .providers import ModelProvider, ScriptExhausted, ToolCall
from .recovery import RunRecovery
from .results import OUTCOMES, RunResult  # noqa: F401 - re-exported for callers
from .resume import RecoveryMixin, introduce_task
from .retry import RetryController
from .spec import TaskSpec
from .timeouts import Deadline
from .tools import ToolCallRecord, ToolRegistry
from .verify import VerificationEngine, apply_criteria


class _RunInterrupted(Exception):
    """Internal control flow: the run stopped while a tool call was in flight."""


class AgentHarness(RecoveryMixin):
    """Compose the subsystems into a loop. Pluggable everything (ADR-001).

    ``policy`` defaults to an empty :class:`PermissionPolicy`, which denies
    every tool call. ``verify=False`` is the ablation used by the evaluation
    experiments ("the same loop without verification"); it is recorded in the
    ``task_start`` event so a log always shows whether verification was on.
    ``tool_timeout`` (default: the retry controller's ``call_timeout``, 30 s;
    ``None`` for no limit) is how long each tool call is waited for.
    """

    def __init__(
        self,
        model: ModelProvider,
        registry: ToolRegistry,
        *,
        policy=None,
        approvals=None,
        context: ContextManager | None = None,
        event_log: EventLog | None = None,
        sandbox=None,
        retry: RetryController | None = None,
        system_prompt: str = "",
        max_turns: int = 10,
        verify: bool = True,
        tool_timeout: float | None = None,
    ) -> None:
        self.model = model
        self.registry = registry
        self.policy = policy if policy is not None else PermissionPolicy()
        self.approvals = approvals
        self.context = context or ContextManager(system_prompt=system_prompt)
        self.events = event_log or EventLog(clock=TickClock())
        self.sandbox = sandbox
        self.retry = retry or RetryController()
        self.tool_timeout = (tool_timeout if tool_timeout is not None
                             else self.retry.call_timeout)
        self.max_turns = max_turns
        self.verify = bool(verify)
        self.engine = VerificationEngine()
        self._deadline: Deadline | None = None
        # Bookkeeping of the current run (unset before the first run).
        self._spec: TaskSpec | None = None
        self._task_id: str | None = None
        self._run_start: int = 0  # event sequence the current run starts at
        self._recovery = RunRecovery()
        self._base_recovery: RunRecovery | None = None
        self._last_ledger: dict = {}

    # ---------------------------------------------------------------- run loop

    def run(
        self,
        task: str | TaskSpec,
        *,
        interrupt_after: int | None = None,
        interrupt_during: str | None = None,
        deadline_seconds: float | None = None,
        context_budget: ContextBudget | None = None,
        _resume: Checkpoint | None = None,
    ) -> RunResult:
        """Run a task. ``interrupt_after`` stops before turn N+1;
        ``interrupt_during`` stops while a call to the named tool is in
        flight (a simulated crash). ``deadline_seconds`` is cooperative: it is
        checked before each model call and each tool call, so a single
        blocking call can overrun it (see :mod:`harness.retry` for timeouts
        that actually interrupt). To continue a checkpoint use
        :meth:`resume`."""
        spec = task if isinstance(task, TaskSpec) else None
        prompt = spec.prompt if spec else str(task)
        task_id = spec.task_id if spec else "adhoc"
        max_turns = spec.max_turns if spec else self.max_turns
        ledger = Ledger(task_id=task_id)
        result = RunResult(task_id=task_id)

        if deadline_seconds is not None and deadline_seconds < 0:
            raise ValueError("deadline_seconds must be zero or positive")
        self._deadline = None if deadline_seconds is None else Deadline(deadline_seconds)
        if context_budget is not None:
            self.context.budget = context_budget

        resumed = {}
        if _resume is not None:
            max_turns = spec.max_turns - _resume.turns_completed
            self._seed_resumed_run(_resume, spec, result)
            resumed = {"resumed_from": _resume.checkpoint_id}
        else:
            self._recovery, self._base_recovery = RunRecovery(), None

        self._spec, self._task_id = spec, task_id
        self._run_start, self._last_ledger = len(self.events), {}
        # Give this run a deterministic identity (task + start position):
        # every event below carries it, so logs can never mix silently.
        # A fresh log adopts the id; a log that already has one (a resumed
        # run continuing the same log) keeps it — resuming IS the same run.
        if not self.events.run_id:
            self.events.set_run_id(f"{task_id}@{len(self.events)}")
        elif not self.events.run_id.startswith(f"{task_id}@") and task_id != "adhoc":
            self.events.append("run_id_warning",
                               message=f"log run_id {self.events.run_id!r} predates task "
                                       f"{task_id!r}; split logs per run for clean attribution")
        self.events.append("task_start", task_id=task_id, tools=self.registry.names(),
                           verify=self.verify, **resumed)
        introduce_task(self.context, spec, prompt,
                       checkpoint_id=_resume.checkpoint_id if _resume is not None else None)

        try:
            self._loop(max_turns, interrupt_after, interrupt_during, ledger, result)
        except _RunInterrupted:
            pass  # the interruption was recorded where it happened
        except ScriptExhausted as err:
            result.error = f"model budget exhausted: {err}"
            result.outcome = "model_budget_exhausted"
            self.events.append("task_error", error=result.error)

        result.files = self.sandbox.snapshot() if self.sandbox else {}
        result.event_count = len(self.events)
        result.ledger = ledger.summary()
        self._last_ledger = dict(result.ledger)
        apply_criteria(result, spec, self.engine, self.verify)
        self.events.append("task_end", task_id=task_id, status=result.status,
                           outcome=result.outcome)
        return result

    def _loop(self, max_turns: int, interrupt_after: int | None, interrupt_during: str | None,
              ledger: Ledger, result: RunResult) -> None:
        for turn in range(1, max_turns + 1):
            if interrupt_after is not None and turn > interrupt_after:
                result.stop_interrupted(self.events, during="", after_turns=result.turns)
                return
            if self._deadline_passed():
                result.stop_at_deadline(self.events)
                return
            result.turns = turn
            self.events.append("turn_start", turn=turn)
            messages = self.context.messages()
            try:
                response = self.model.complete(messages, self.registry.describe_all())
            except ScriptExhausted:
                raise  # a budget outcome, not a provider failure
            except Exception as err:  # noqa: BLE001 - a provider failure is an outcome
                result.stop_on_model_error(self.events, self.model.name, err)
                return
            ledger.record(self.model.name, response.usage)
            self.events.append(
                "model_call", model=self.model.name,
                prompt_tokens=response.usage.prompt_tokens,
                completion_tokens=response.usage.completion_tokens,
            )

            if not response.tool_calls:
                result.final_answer = response.text
                result.agent_reported_completion = True
                result.outcome = "agent_reported_completion"
                self.events.append("final_answer", answer=response.text)
                self.events.append("turn_end", turn=turn)
                return

            for call in response.tool_calls:
                if interrupt_during is not None and call.name == interrupt_during:
                    # The call is logged but never run: it was "in flight".
                    self.events.append("tool_call", name=call.name, arguments=call.arguments,
                                        idempotent=self._is_idempotent(call.name))
                    result.stop_interrupted(self.events, during=call.name, after_turns=turn - 1)
                    raise _RunInterrupted
                if self._deadline_passed():
                    result.stop_at_deadline(self.events)
                    return
                result.tool_calls.append(self._execute_call(call))
            self.context.add_assistant(response.text, [
                {"id": call.id, "name": call.name, "arguments": call.arguments}
                for call in response.tool_calls
            ])
            self.events.append("turn_end", turn=turn)
            compact_if_crowded(self.context, self.events)
        result.error = f"turn budget exhausted after {max_turns} turns"
        result.outcome = "turn_budget_exhausted"

    def _execute_call(self, call: ToolCall) -> ToolCallRecord:
        """Gate, guard, execute and record one tool call. Never raises."""
        return CallRunner(self.registry, self.policy, self.approvals, self.retry,
                          self.context, self.events, self._recovery,
                          timeout=self.tool_timeout).execute(call)

    def _is_idempotent(self, tool_name: str) -> bool:
        tool = self.registry.get(tool_name)
        return bool(tool and tool.idempotent)

    def _deadline_passed(self) -> bool:
        return self._deadline is not None and self._deadline.expired
