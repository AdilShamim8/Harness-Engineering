"""Task specifications and acceptance criteria.

A spec is how a harness states *what done means* before work starts.
Module 03 covers the spec-first workflow; the verification engine
(:mod:`harness.verify`) checks specs against run artifacts.

Criteria built with the named builders below (:func:`file_exists`,
:func:`tool_called`, :func:`tool_succeeded`, :func:`answer_contains`,
:func:`file_contains`) can be serialized, so a checkpoint can carry the
task's acceptance criteria into a resumed session. A criterion built from
an arbitrary callable works for verification but cannot be checkpointed —
:meth:`Criterion.to_dict` refuses rather than silently dropping it.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass
class CriterionResult:
    """Outcome of one acceptance check."""

    name: str
    passed: bool
    reason: str = ""


class Criterion:
    """One acceptance check: a name and a deterministic predicate.

    ``kind`` names the builder that produced the check (``"custom"`` for a
    plain callable) and ``params`` holds the builder's arguments. Together
    they are the serializable form of the criterion.
    """

    def __init__(self, name: str, check: object, kind: str = "custom",
                 params: dict | None = None) -> None:
        self.name = name
        self.check = check  # callable(dict) -> bool; dict = run artifacts
        self.kind = kind
        self.params = dict(params or {})

    def evaluate(self, artifacts: dict) -> CriterionResult:
        try:
            passed = bool(self.check(artifacts))
            reason = "" if passed else "check returned False"
        except Exception as err:  # noqa: BLE001 - a failing check is a failed criterion
            passed = False
            reason = f"check raised {type(err).__name__}: {err}"
        return CriterionResult(name=self.name, passed=passed, reason=reason)

    def to_dict(self) -> dict:
        """Serializable form. Raises for a custom callable: a checkpoint that
        dropped its criteria would resume into a run nobody can verify."""
        if self.kind == "custom":
            raise ValueError(
                f"criterion {self.name!r} is a custom callable and cannot be serialized; "
                "build it with a named builder (file_exists, tool_called, tool_succeeded, "
                "answer_contains, file_contains) to checkpoint it"
            )
        return {"kind": self.kind, "params": dict(self.params)}

    def __repr__(self) -> str:
        return f"Criterion(name={self.name!r}, kind={self.kind!r})"


_CRITERION_BUILDERS: dict[str, Callable[..., Criterion]] = {}


def register_criterion_builder(kind: str, builder: Callable[..., Criterion]) -> None:
    """Make ``kind`` a serializable criterion kind (extension point for labs)."""
    _CRITERION_BUILDERS[kind] = builder


def criterion_from_dict(data: dict) -> Criterion:
    """Rebuild a criterion written by :meth:`Criterion.to_dict`."""
    kind = data.get("kind")
    if kind not in _CRITERION_BUILDERS:
        raise ValueError(
            f"unknown criterion kind {kind!r}; known kinds: {sorted(_CRITERION_BUILDERS)}"
        )
    return _CRITERION_BUILDERS[kind](**data.get("params", {}))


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

    def to_dict(self) -> dict:
        """Serializable form (raises if a criterion is a custom callable)."""
        return {
            "task_id": self.task_id,
            "prompt": self.prompt,
            "max_turns": self.max_turns,
            "context_notes": self.context_notes,
            "untrusted_inputs": list(self.untrusted_inputs),
            "criteria": [criterion.to_dict() for criterion in self.criteria],
        }

    @classmethod
    def from_dict(cls, data: dict) -> TaskSpec:
        return cls(
            task_id=data["task_id"],
            prompt=data["prompt"],
            criteria=[criterion_from_dict(item) for item in data.get("criteria", [])],
            max_turns=int(data.get("max_turns", 10)),
            context_notes=data.get("context_notes", ""),
            untrusted_inputs=list(data.get("untrusted_inputs", [])),
        )


def _criterion(kind: str, name: str, check: object, **params) -> Criterion:
    return Criterion(name=name, check=check, kind=kind, params=params)


def file_exists(path: str) -> Criterion:
    """A workspace file exists and is non-empty."""

    def check(artifacts: dict) -> bool:
        files = artifacts.get("files", {})
        return path in files and files[path].get("content", "") != ""

    return _criterion("file_exists", f"file exists: {path}", check, path=path)


def file_contains(path: str, text: str) -> Criterion:
    """A workspace file exists and contains ``text`` (case-sensitive)."""

    def check(artifacts: dict) -> bool:
        files = artifacts.get("files", {})
        return path in files and text in files[path].get("content", "")

    return _criterion("file_contains", f"file contains {text!r}: {path}", check,
                      path=path, text=text)


def tool_called(tool_name: str) -> Criterion:
    """The agent issued a call to a named tool — whether or not it succeeded."""

    def check(artifacts: dict) -> bool:
        return any(call.get("name") == tool_name for call in artifacts.get("tool_calls", []))

    return _criterion("tool_called", f"tool called: {tool_name}", check, tool_name=tool_name)


def tool_succeeded(tool_name: str) -> Criterion:
    """A call to the named tool actually succeeded. Stricter than
    :func:`tool_called`: a denied or failed call does not count."""

    def check(artifacts: dict) -> bool:
        return any(call.get("name") == tool_name and call.get("ok") is True
                   for call in artifacts.get("tool_calls", []))

    return _criterion("tool_succeeded", f"tool succeeded: {tool_name}", check,
                      tool_name=tool_name)


def answer_contains(needle: str) -> Criterion:
    """The final answer contains a string (case-insensitive)."""

    def check(artifacts: dict) -> bool:
        return needle.lower() in str(artifacts.get("final_answer", "")).lower()

    return _criterion("answer_contains", f"answer contains {needle!r}", check, needle=needle)


for _kind, _builder in (
    ("file_exists", file_exists),
    ("file_contains", file_contains),
    ("tool_called", tool_called),
    ("tool_succeeded", tool_succeeded),
    ("answer_contains", answer_contains),
):
    register_criterion_builder(_kind, _builder)
