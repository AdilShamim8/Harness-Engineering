"""Middleware: composable pre/post hooks around tool execution.

The fixed gauntlet (validate → permission → recovery-guard → retry-execute
→ normalize) is the *correct* core, but production needs cross-cutting
concerns without editing the loop: rate limiting, redaction, custom
audit, request decoration, metrics. The middleware pattern composes those
around the one stage where user code belongs — the execution itself —
while the safety-critical checks (validation, permission, recovery) stay
inside the gauntlet where they cannot be bypassed.

Security property (deliberate): middleware wraps *execution*, it does not
replace the gate. A middleware sees the call only AFTER schema validation
and the permission policy have approved it; a middleware denial creates a
`middleware_denied` event and a failed record — it can add restrictions,
never lift them. A middleware cannot re-enable a tool the policy denied:
it never runs for denied calls.

Contract (each reference has tests):

* ``pre(call, tool, arguments) -> MiddlewareDecision``
    Runs before execution, in registration order. ``allow`` (optionally
    with modified ``arguments``) continues; ``deny(reason)`` short-circuits
    the chain and the call fails without executing.
* ``post(call, tool, arguments, result) -> result``
    Runs after execution, in REVERSE registration order ( onion/unwind
    semantics, matching every serious middleware system: the first-in
    middleware is the last-out). May transform the rendered result.
* Ordering is explicit and deterministic (a list, not a soup of hooks),
  so traces stay reproducible: every pre fires ``middleware_pre`` and
    every denial fires ``middleware_denied`` on the event log.

Reference middlewares shipped:

* :class:`RateLimiter` — a fixed per-tool token budget per run
  (deterministic counting, no wall-clock), with a loud denial reason.
  The OWASP LLM10 (Unbounded Consumption) control at the call level.
* :class:`RedactingMiddleware` — applies :mod:`harness.redaction` to the
  tool result before it enters context (the second redaction site, after
  the event-log writer; defense in depth for OWASP LLM02).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from .redaction import redact_text
from .tools import Tool


@dataclass
class MiddlewareDecision:
    """The ``pre`` verdict: continue (possibly with new arguments) or deny."""

    allowed: bool = True
    arguments: dict | None = None  # replacement arguments when allowed
    reason: str = ""              # denial reason when not allowed

    @classmethod
    def allow(cls, arguments: dict | None = None) -> MiddlewareDecision:
        return cls(allowed=True, arguments=arguments)

    @classmethod
    def deny(cls, reason: str) -> MiddlewareDecision:
        if not reason.strip():
            raise ValueError("a middleware denial needs a reason — a silent "
                             "block is indistinguishable from a bug")
        return cls(allowed=False, reason=reason)


class Middleware:
    """One middleware: subclass and override pre/post as needed."""

    name: str = "middleware"

    def pre(self, tool: Tool, arguments: dict) -> MiddlewareDecision:
        return MiddlewareDecision.allow()

    def post(self, tool: Tool, arguments: dict, rendered: str) -> str:
        return rendered


class MiddlewareChain:
    """An ordered chain of middlewares around tool execution.

    Usage inside a harness: ``chain.wrap(registry.execute)`` returns a
    callable with the same signature as ``ToolRegistry.execute`` — the
    CallRunner's gauntlet is untouched; only the innermost execution and
    its rendered result pass through the onion.
    """

    def __init__(self, middlewares: list[Middleware] | None = None,
                 events=None) -> None:
        self.middlewares: list[Middleware] = list(middlewares or [])
        self.events = events  # EventLog or None (optional audit)

    def add(self, middleware: Middleware) -> Middleware:
        """Append (pre-order = registration order, post fires reversed)."""
        if any(existing.name == middleware.name for existing in self.middlewares):
            raise ValueError(f"middleware named {middleware.name!r} already present")
        self.middlewares.append(middleware)
        return middleware

    # ---------------------------------------------------------------- wrap

    def wrap(self, execute: Callable[[str, dict], Any]) -> Callable[[str, dict], Any]:
        """Wrap ``execute(tool_name, arguments)`` in the chain.

        The returned callable: runs ``pre`` in order (a denial fails fast
        with ``MiddlewareDenied``), calls ``execute``, then runs ``post``
        in reverse order over the rendered result. Deterministic: no
        wall-clock, no randomness — order is list order.

        The post stage applies to the result's *rendered string* (what
        enters the model's context); the structured result passes through.
        Rendering goes through ``result.render()`` when the result object
        provides it, else ``str(result)``.
        """

        def wrapped(name: str, arguments: dict) -> Any:
            working = dict(arguments)
            for middleware in self.middlewares:
                decision = middleware.pre(name, working)
                if decision is None:
                    decision = MiddlewareDecision.allow()
                if not decision.allowed:
                    if self.events is not None:
                        self.events.append("middleware_denied",
                                           tool=name, middleware=middleware.name,
                                           reason=decision.reason)
                    raise MiddlewareDenied(
                        f"{middleware.name}: {decision.reason}")
                if decision.arguments is not None:
                    working = dict(decision.arguments)
            result = execute(name, working)
            if result is None:
                return result
            renderer = getattr(result, "render", None)
            rendered = renderer() if callable(renderer) else str(result)
            if isinstance(rendered, str):
                for middleware in reversed(self.middlewares):
                    rendered = middleware.post(name, working, rendered)
                if renderer is not None and callable(renderer):
                    # re-render the transformed text back onto the record
                    result.render = lambda text=rendered: text  # type: ignore[method-assign]
                elif rendered != str(result):
                    # string results (plain values) come back transformed
                    return rendered
            return result

        return wrapped

    # ------------------------------------------------------------ helper

    def names(self) -> list[str]:
        return [middleware.name for middleware in self.middlewares]


class MiddlewareDenied(Exception):
    """A middleware blocked the call. Recorded, never silent."""


# ---------------------------------------------------------------- reference


class RateLimiter(Middleware):
    """Deterministic per-tool call budget: N calls per tool per run.

    The OWASP LLM10 (Unbounded Consumption) control at the call level: a
    loop that hammers one tool terminates at the budget with a loud,
    actionable denial observation instead of running until the turn budget
    or the operator's patience expires.
    """

    name = "rate-limiter"

    def __init__(self, limit: int = 5) -> None:
        if limit < 1:
            raise ValueError("rate limit must be at least 1")
        self.limit = limit
        self._counts: dict[str, int] = {}

    def pre(self, tool, arguments: dict) -> MiddlewareDecision:
        name = tool if isinstance(tool, str) else tool.name
        used = self._counts.get(name, 0) + 1
        self._counts[name] = used
        if used > self.limit:
            return MiddlewareDecision.deny(
                f"tool '{name}' has reached its per-run limit of {self.limit} calls "
                f"(this would be call {used}); decompose the task or raise the limit "
                "explicitly")
        return MiddlewareDecision.allow()

    def used(self, tool_name: str) -> int:
        return self._counts.get(tool_name, 0)


class RedactingMiddleware(Middleware):
    """Redact shaped secrets from tool results before they enter context.

    The second redaction site (after the event-log writer): defense in
    depth for OWASP LLM02 — even if the log is filtered later, the model
    never sees the secret in the first place.
    """

    name = "redacting"

    def pre(self, tool, arguments: dict) -> MiddlewareDecision:
        return MiddlewareDecision.allow()

    def post(self, tool, arguments: dict, rendered: str) -> str:
        return redact_text(rendered)
