"""Checkpoints: durable snapshots for interruption and resume.

A checkpoint captures everything a later session needs to continue *the
same run*: the context window and session state, plus the durable-recovery
fields — the task spec (so the resumed run can still be verified), how
much turn budget remains, the event-log offset, the operation that was in
flight when the run stopped, and the calls that already completed (so a
resumed agent does not repeat side effects). On resume, the agent
continues from the last checkpoint instead of restarting (Modules 05, 13).

A checkpoint id becomes a file name, so ids are validated before use: a
value such as ``../../escape`` is rejected instead of writing outside the
checkpoint directory.
"""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

_CHECKPOINT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$")
_FIELDS = (
    "checkpoint_id", "task_id", "created_at", "context_messages", "system_prompt", "scratch",
    "pending_steps", "status", "note", "spec", "turns_completed", "event_offset",
    "pending_operation", "completed_operations", "prior_tool_calls", "refused_operations",
    "prior_ledger", "workspace_root",
)


def validate_checkpoint_id(checkpoint_id: object) -> str:
    """Return the id if it is a safe file-name component; raise ValueError otherwise."""
    if not isinstance(checkpoint_id, str) or not _CHECKPOINT_ID.match(checkpoint_id):
        raise ValueError(
            f"invalid checkpoint id {checkpoint_id!r}: use 1-100 characters from "
            "letters, digits, '_', '.' and '-', starting with a letter or digit"
        )
    return checkpoint_id


@dataclass
class Checkpoint:
    checkpoint_id: str
    task_id: str
    created_at: float
    context_messages: list[dict] = field(default_factory=list)
    system_prompt: str = ""
    scratch: str = ""
    pending_steps: list[str] = field(default_factory=list)
    status: str = "interrupted"
    note: str = ""
    # Durable recovery. Checkpoints written before these fields existed load
    # with their defaults: no spec, no remaining-budget information, no history.
    spec: dict | None = None  # TaskSpec.to_dict() — the task and its acceptance criteria
    turns_completed: int = 0  # turns finished before the checkpoint
    event_offset: int = 0  # number of events logged before the checkpoint
    pending_operation: dict | None = None  # tool call in flight when the run stopped
    completed_operations: list[dict] = field(default_factory=list)  # successful non-idempotent calls
    prior_tool_calls: list[dict] = field(default_factory=list)  # [{"name", "ok"}] from earlier sessions
    refused_operations: list[str] = field(default_factory=list)  # signatures that must not be replayed
    prior_ledger: dict = field(default_factory=dict)  # token/cost totals from earlier sessions
    workspace_root: str = ""  # where the run's files live; the workspace is restored separately

    def __post_init__(self) -> None:
        validate_checkpoint_id(self.checkpoint_id)

    def to_dict(self) -> dict:
        return {name: getattr(self, name) for name in _FIELDS}

    @classmethod
    def from_dict(cls, data: dict) -> Checkpoint:
        unknown = sorted(set(data) - set(_FIELDS))
        if unknown:
            raise ValueError(
                f"checkpoint {data.get('checkpoint_id')!r} has unknown fields {unknown} "
                "(written by a newer version of MiniHarness?)"
            )
        return cls(**data)


class CheckpointManager:
    """Saves checkpoints as JSON files in a directory; lists and loads them."""

    def __init__(self, directory: Path | str) -> None:
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)

    def _path(self, checkpoint_id: str) -> Path:
        return self.directory / f"{validate_checkpoint_id(checkpoint_id)}.json"

    def save(self, checkpoint: Checkpoint) -> Path:
        """Write atomically: a crash mid-write never leaves a half-written resume point."""
        path = self._path(checkpoint.checkpoint_id)
        body = json.dumps(checkpoint.to_dict(), sort_keys=True, indent=2)
        temporary = path.with_name(f"{path.name}.tmp-{os.getpid()}")
        temporary.write_text(body, encoding="utf-8")
        os.replace(temporary, path)
        return path

    def load(self, checkpoint_id: str) -> Checkpoint:
        path = self._path(checkpoint_id)
        if not path.exists():
            raise FileNotFoundError(f"no checkpoint '{checkpoint_id}' in {self.directory}")
        return Checkpoint.from_dict(json.loads(path.read_text(encoding="utf-8")))

    def latest(self) -> Checkpoint | None:
        """Most recently created checkpoint — the resume point after a crash."""
        checkpoints = self.list()
        return checkpoints[-1] if checkpoints else None

    def list(self) -> list[Checkpoint]:
        items = [
            Checkpoint.from_dict(json.loads(path.read_text(encoding="utf-8")))
            for path in sorted(self.directory.glob("*.json"))
        ]
        items.sort(key=lambda item: item.created_at)
        return items

    @staticmethod
    def make_id(task_id: str, sequence: int) -> str:
        """A safe, readable id: the task id reduced to file-name characters."""
        safe = re.sub(r"[^A-Za-z0-9_.-]", "_", str(task_id))
        safe = re.sub(r"^[^A-Za-z0-9]+", "", safe) or "task"
        return validate_checkpoint_id(f"{safe}-cp{sequence:03d}")

    def capture(self, *, task_id: str, sequence: int, context, session,
                note: str = "", **recovery) -> Checkpoint:
        """Convenience: snapshot current context and session state.

        ``recovery`` carries the durable fields (``spec``, ``turns_completed``,
        ``event_offset``, ``pending_operation``, ``completed_operations``,
        ``prior_tool_calls``, ``refused_operations``, ``prior_ledger``,
        ``workspace_root``).
        """
        return Checkpoint(
            checkpoint_id=self.make_id(task_id, sequence),
            task_id=task_id,
            created_at=time.time(),
            context_messages=list(context.history),
            system_prompt=context.system_prompt,
            scratch=context.scratch,
            pending_steps=list(getattr(session, "pending_steps", [])),
            status="interrupted",
            note=note,
            **recovery,
        )
