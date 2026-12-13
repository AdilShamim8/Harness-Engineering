"""Lab 14 reference solution: ownership with leases and epochs."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Claim:
    owner: str
    epoch: int


class Coordinator:
    """Assigns exclusive resource ownership per epoch. Restart bumps the epoch."""

    def __init__(self) -> None:
        self.epoch = 0
        self.claims: dict[str, Claim] = {}

    def restart(self) -> int:
        self.epoch += 1
        self.claims.clear()
        return self.epoch

    def assign(self, resource: str, agent: str) -> Claim:
        existing = self.claims.get(resource)
        if existing is not None:
            if existing.owner != agent:
                raise PermissionError(
                    f"{resource!r} already owned by {existing.owner!r} (epoch {existing.epoch})"
                )
            return existing
        claim = Claim(owner=agent, epoch=self.epoch)
        self.claims[resource] = claim
        return claim

    def valid(self, resource: str, claim: Claim) -> bool:
        current = self.claims.get(resource)
        return current is not None and current == claim and claim.epoch == self.epoch

    def orphans(self) -> list[str]:
        return [resource for resource, claim in self.claims.items()
                if claim.epoch != self.epoch]


@dataclass
class AgentWork:
    agent: str
    completed: dict = field(default_factory=dict)  # resource -> writes performed

    def run(self, coordinator: Coordinator, resource: str, claim: Claim, write_fn) -> dict:
        """Execute only with a valid, current-epoch claim for this agent."""
        if not coordinator.valid(resource, claim) or claim.owner != self.agent:
            return {"status": "rejected", "reason": "stale claim"}
        result = write_fn()
        self.completed[resource] = result
        return {"status": "done", "result": result}
