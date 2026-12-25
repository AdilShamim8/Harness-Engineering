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
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

_CHECKPOINT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$")
_FIELDS = (
    "checkpoint_id", "task_id", "created_at", "context_messages", "system_prompt", "scratch",
    "pending_steps", "status", "note", "spec", "turns_completed", "event_offset",
    "pending_operation", "completed_operations", "prior_tool_calls", "refused_operations",
    "prior_ledger", "workspace_root", "schema_version", "run_id",
)

# The migration chain: each step upgrades a checkpoint dict from version N
# to N+1. Version 0 is "no schema_version field at all" — every checkpoint
# written before versioning existed. New versions append their migration
# here; from_dict applies the chain in order and stamps the result.
CHECKPOINT_SCHEMA_VERSION = 2


def _migrate_v0_to_v1(data: dict) -> dict:
    """v0 (unversioned) -> v1: stamp the version.

    Unversioned checkpoints already had this exact field set (they are the
    pre-versioning format); migration is the stamp plus nothing else."""
    data = dict(data)
    data["schema_version"] = 1
    return data


def _migrate_v1_to_v2(data: dict) -> dict:
    """v1 -> v2: add ``run_id`` (the event-log run identity, G-02).

    Older checkpoints carry no run identity: resume without one starts a
    fresh identity — recorded honestly in the migrated dict as empty."""
    data = dict(data)
    data["schema_version"] = 2
    data.setdefault("run_id", "")
    return data


_MIGRATIONS: dict[int, Callable[[dict], dict]] = {
    0: _migrate_v0_to_v1,
    1: _migrate_v1_to_v2,
}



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
    # Versioning (v2, G-04): schema_version lets from_dict migrate older
    # checkpoints instead of silently misreading them; run_id carries the
    # event-log identity so a resumed run keeps attribution (G-02).
    schema_version: int = CHECKPOINT_SCHEMA_VERSION
    run_id: str = ""

    def __post_init__(self) -> None:
        validate_checkpoint_id(self.checkpoint_id)

    def to_dict(self) -> dict:
        return {name: getattr(self, name) for name in _FIELDS}

    @classmethod
    def from_dict(cls, data: dict) -> Checkpoint:
        """Load a checkpoint dict, migrating it up the chain first.

        Version 0 = no ``schema_version`` key (pre-versioning format).
        Each migration in ``_MIGRATIONS`` upgrades one step; the chain
        runs to :data:`CHECKPOINT_SCHEMA_VERSION`. Unknown fields are
        still refused loudly — a *newer* writer's fields cannot be
        guessed, only rejected with a clear message.
        """
        data = dict(data)
        version = data.get("schema_version", 0)
        if not isinstance(version, int) or version < 0:
            raise ValueError(f"checkpoint {data.get('checkpoint_id')!r} has an "
                             f"unreadable schema_version {version!r}")
        if version > CHECKPOINT_SCHEMA_VERSION:
            # A *newer* writer produced this file: this reader cannot know
            # what its fields mean. Downgrading would corrupt it silently —
            # refuse, loudly, and name the gap.
            raise ValueError(
                f"checkpoint {data.get('checkpoint_id')!r} is at schema version "
                f"{version}, newer than this MiniHarness's "
                f"{CHECKPOINT_SCHEMA_VERSION}; upgrade MiniHarness before "
                "loading it")
        while version < CHECKPOINT_SCHEMA_VERSION:
            migrate = _MIGRATIONS.get(version)
            if migrate is None:
                raise ValueError(
                    f"checkpoint {data.get('checkpoint_id')!r} is at schema "
                    f"version {version} with no migration path to "
                    f"{CHECKPOINT_SCHEMA_VERSION} (newer writer? corrupt file?)")
            data = migrate(data)
            version = data["schema_version"]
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
