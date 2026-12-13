"""Lab 04 reference solution: budgets, truncation, compaction, ledger."""

from __future__ import annotations

from dataclasses import dataclass


def tokens(text: str) -> int:
    return len(text) // 4 + 1


@dataclass
class Budget:
    system: int = 1000
    history: int = 4000
    tool_results: int = 2000
    scratch: int = 1000

    @property
    def total(self) -> int:
        return self.system + self.history + self.tool_results + self.scratch


class Context:
    """Region-budgeted context with ledger-preserving compaction."""

    def __init__(self, system_prompt: str = "", budget: Budget | None = None) -> None:
        self.system_prompt = system_prompt
        self.budget = budget or Budget()
        self.history: list[dict] = []
        self.scratch = ""
        self.truncated_results = 0
        self.dropped_messages = 0
        self.compactions = 0

    def add_tool_result(self, name: str, content: str) -> None:
        limit = self.budget.tool_results
        if tokens(content) > limit:
            dropped = tokens(content) - limit
            # reserve room for the marker itself so the result fits the region
            keep_chars = max(0, limit - 8) * 4
            content = content[:keep_chars] + f"…[truncated, {dropped} tokens dropped]"
            self.truncated_results += 1
        self.history.append({"role": "tool", "name": name, "content": content})

    def add_user(self, text: str) -> None:
        self.history.append({"role": "user", "content": text})

    def set_scratch(self, text: str) -> None:
        self.scratch = text[: self.budget.scratch * 4]

    def messages(self) -> list[dict]:
        assembled: list[dict] = [{"role": "system", "content": self.system_prompt}]
        if self.scratch:
            assembled.append({"role": "system", "content": f"[scratchpad]\n{self.scratch}"})
        remaining = self.budget.history
        kept: list[dict] = []
        for message in reversed(self.history):
            cost = tokens(str(message.get("content", "")))
            if cost > remaining:
                break
            remaining -= cost
            kept.append(message)
        self.dropped_messages = len(self.history) - len(kept)
        return assembled + list(reversed(kept))

    def compact(self, strategy: str = "summarize", keep_last: int = 4) -> dict:
        """Drop oldest beyond keep_last; summarize what dropped (idempotently).

        The summary always retains the ACTION LEDGER (which tools were
        called) - losing it makes the model repeat completed calls.
        Idempotent: never drops the previous compacted-history marker.
        """
        markers = [m for m in self.history if str(m.get("content", "")).startswith("[compacted history]")]
        droppable = [m for m in self.history if m not in markers]
        if len(droppable) <= keep_last:
            return {"dropped": 0}
        to_drop = droppable[:-keep_last] if keep_last else droppable
        if not to_drop:
            return {"dropped": 0}
        self.history = markers + droppable[-keep_last:] if keep_last else markers[:]
        summary = self._ledger_summary(to_drop)
        self.history.insert(0, {"role": "system", "content": f"[compacted history]\n{summary}"})
        self.compactions += 1
        return {"dropped": len(to_drop), "summary": summary}

    @staticmethod
    def _ledger_summary(dropped: list[dict]) -> str:
        """Extractive summary: first sentences + the action ledger."""
        tool_calls = [m["name"] for m in dropped if m.get("role") == "tool"]
        first_lines = []
        for message in dropped:
            content = str(message.get("content", "")).strip()
            if content and not content.startswith("["):
                first_lines.append(f"- {message.get('role')}: {content.split('.')[0][:100]}")
            if len(first_lines) >= 3:
                break
        ledger = ", ".join(tool_calls) if tool_calls else "no tool calls"
        return (f"{len(dropped)} messages compacted. Tool calls already made: {ledger}. "
                "Do not repeat these. " + " ".join(first_lines))

    def stats(self) -> dict:
        assembled = self.messages()
        return {
            "assembled_tokens": sum(tokens(str(m.get("content", ""))) for m in assembled),
            "messages_kept": len(assembled),
            "dropped_messages": self.dropped_messages,
            "truncated_results": self.truncated_results,
            "compactions": self.compactions,
        }
