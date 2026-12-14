"""Context management: budgets, priorities, truncation and compaction.

The context manager decides what the model sees on every call. Budgets
make those decisions explicit; compaction keeps long tasks inside the
window. The offline ``summarize`` strategy is deliberately *extractive*
(keep first sentences and counts) so it stays deterministic — real
deployments would call the model for summarization, at the cost of
determinism (a trade-off discussed in Module 03).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ContextBudget:
    """Token budget per region. ``-1`` means unlimited."""

    system: int = 1000
    history: int = 4000
    tool_results: int = 2000
    scratch: int = 1000

    @property
    def total(self) -> int:
        return self.system + self.history + self.tool_results + self.scratch


def _tokens(text: str) -> int:
    """Deterministic token estimate (~4 chars/token), fine for teaching."""
    return len(text) // 4 + 1


class ContextExhausted(RuntimeError):
    """Raised when a message cannot fit even after compaction."""


class ContextManager:
    """Assembles the per-call message list under a token budget."""

    def __init__(self, system_prompt: str = "", budget: ContextBudget | None = None) -> None:
        self.system_prompt = system_prompt
        self.budget = budget or ContextBudget()
        self.history: list[dict] = []  # user / assistant / tool messages, in order
        self.scratch: str = ""
        self.compactions = 0

    # -- mutation ---------------------------------------------------------------

    def add_user(self, text: str) -> dict:
        message = {"role": "user", "content": text}
        self.history.append(message)
        return message

    def add_assistant(self, text: str, tool_calls: list[dict] | None = None) -> dict:
        message = {"role": "assistant", "content": text}
        if tool_calls:
            message["tool_calls"] = tool_calls
        self.history.append(message)
        return message

    def add_tool_result(self, name: str, content: str) -> dict:
        message = {"role": "tool", "name": name, "content": self._truncate(content, self.budget.tool_results)}
        self.history.append(message)
        return message

    def set_scratch(self, text: str) -> None:
        self.scratch = self._truncate(text, self.budget.scratch)

    # -- assembly ---------------------------------------------------------------

    def messages(self) -> list[dict]:
        """Assemble the message list: system, scratch, budgeted history."""
        assembled: list[dict] = [{"role": "system", "content": self.system_prompt}]
        if self.scratch:
            assembled.append({"role": "system", "content": f"[scratchpad]\n{self.scratch}"})
        remaining = self.budget.history
        kept: list[dict] = []
        for message in reversed(self.history):  # newest messages win the budget
            cost = _tokens(str(message.get("content", "")))
            if cost > remaining:
                break
            remaining -= cost
            kept.append(message)
        assembled.extend(reversed(kept))
        return assembled

    # -- compaction -------------------------------------------------------------

    def compact(self, strategy: str = "truncate", keep_last: int = 4) -> dict:
        """Shrink history. Returns a record of what was compacted.

        ``truncate`` drops the oldest messages beyond ``keep_last``.
        ``summarize`` additionally keeps an extractive summary of what was
        dropped, so the agent does not lose the thread entirely.
        """
        if len(self.history) <= keep_last:
            return {"strategy": strategy, "dropped": 0, "summary": ""}
        dropped = self.history[:-keep_last]
        self.history = self.history[-keep_last:]
        summary = self._extractive_summary(dropped) if strategy == "summarize" else ""
        if summary:
            self.history.insert(0, {"role": "system", "content": f"[compacted history]\n{summary}"})
        self.compactions += 1
        return {"strategy": strategy, "dropped": len(dropped), "summary": summary}

    # -- helpers ----------------------------------------------------------------

    def _truncate(self, text: str, limit: int) -> str:
        if limit < 0 or _tokens(text) <= limit:
            return text
        keep_chars = limit * 4
        return text[:keep_chars] + f"\n…[truncated, {_tokens(text) - limit} tokens dropped]"

    @staticmethod
    def _extractive_summary(messages: list[dict]) -> str:
        counts: dict[str, int] = {}
        first_lines: list[str] = []
        for message in messages:
            role = message.get("role", "?")
            counts[role] = counts.get(role, 0) + 1
            content = str(message.get("content", "")).strip()
            first_sentence = content.split(".")[0][:120]
            if first_sentence and len(first_lines) < 3:
                first_lines.append(f"- {role}: {first_sentence}")
        return f"{len(messages)} messages compacted ({counts}); earliest: " + " | ".join(first_lines)


def compact_if_crowded(manager: ContextManager, events, threshold: float = 0.8) -> dict:
    """Compact ``manager`` when its assembled context nears the total budget.

    Returns the compaction record, or an empty record when nothing was done.
    ``events`` is the run's event log (anything with ``append(kind, **data)``).
    """
    tokens = sum(_tokens(str(message.get("content", ""))) for message in manager.messages())
    if tokens <= int(manager.budget.total * threshold):
        return {"strategy": "", "dropped": 0, "summary": ""}
    record = manager.compact(strategy="summarize")
    events.append("context_compacted", **record)
    return record


@dataclass
class ContextStats:
    assembled_tokens: int = 0
    messages_kept: int = 0
    compactions: int = 0
    tool_results: int = 0

    @classmethod
    def from_manager(cls, manager: ContextManager, assembled: list[dict]) -> ContextStats:
        return cls(
            assembled_tokens=sum(_tokens(str(message.get("content", ""))) for message in assembled),
            messages_kept=len(assembled),
            compactions=manager.compactions,
            tool_results=sum(1 for message in manager.history if message.get("role") == "tool"),
        )
