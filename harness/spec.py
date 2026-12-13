"""Task specifications and acceptance criteria.

A spec is how a harness states *what done means* before work starts.
Module 03 covers the spec-first workflow; the verification engine
(:mod:`harness.verify`) checks specs against run artifacts.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Criterion:
    """One acceptance check: a name and a deterministic predicate."""

    name: str
    check: object  # callable(dict) -> bool; dict = run artifacts (tool results, files, final answer)

    def evaluate(self, artifacts: dict) -> CriterionResult:
        try:
            passed = bool(self.check(artifacts))
            reason = "" if passed else "check returned False"
        except Exception as err:  # noqa: BLE001 - a failing check is a failed criterion
            passed = False
            reason = f"check raised {type(err).__name__}: {err}"
        return CriterionResult(name=self.name, passed=passed, reason=reason)


@dataclass
class CriterionResult:
    name: str
    passed: bool
    reason: str = ""


@dataclass
class TaskSpec:
    """A task plus its acceptance criteria and constraints."""

    task_id: str
    prompt: str
    criteria: list[Criterion] = field(default_factory=list)
    max_turns: int = 10
    context_notes: str = ""  # repository knowledge, constraints, conventions
    untrusted_inputs: list[str] = field(default_factory=list)  # content that must be treated as data

    def passes(self, artifacts: dict) -> list[CriterionResult]:
        return [criterion.evaluate(artifacts) for criterion in self.criteria]

    @property
    def accepted(self) -> list[str]:
        return [criterion.name for criterion in self.criteria]


def file_exists(path: str) -> Criterion:
    """Convenience criterion: a workspace file exists and is non-empty."""

    def check(artifacts: dict) -> bool:
        files = artifacts.get("files", {})
        return path in files and files[path].get("content", "") != ""

    return Criterion(name=f"file exists: {path}", check=check)


def tool_called(tool_name: str) -> Criterion:
    """Convenience criterion: the agent called a named tool at least once."""

    def check(artifacts: dict) -> bool:
        return any(call.get("name") == tool_name for call in artifacts.get("tool_calls", []))

    return Criterion(name=f"tool called: {tool_name}", check=check)


def answer_contains(needle: str) -> Criterion:
    """Convenience criterion: the final answer contains a string."""

    def check(artifacts: dict) -> bool:
        return needle.lower() in str(artifacts.get("final_answer", "")).lower()

    return Criterion(name=f"answer contains {needle!r}", check=check)
