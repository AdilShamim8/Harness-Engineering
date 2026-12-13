"""Planning: task decomposition into steps.

The planner turns a task (and optional hints) into an ordered list of
steps. The offline planner is template-based and fully deterministic —
a *policy* planner, not a model. In production the planner often calls
the model; the interface stays identical (Module 07).
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Step:
    """One unit of work: a tool call the executor will perform."""

    step_id: str
    description: str
    tool: str | None = None
    arguments: dict = field(default_factory=dict)
    depends_on: list[str] = field(default_factory=list)  # step_ids that must finish first
    critical: bool = False  # failure = plan failure (vs. skip and continue)


@dataclass
class Plan:
    task_id: str
    steps: list[Step] = field(default_factory=list)
    goal: str = ""

    def ready_steps(self, completed: set[str], failed: set[str] | None = None) -> list[Step]:
        """Steps whose dependencies are satisfied (and not failed upstream)."""
        failed = failed or set()
        blocked: set[str] = set()
        for step in self.steps:
            if step.step_id in failed:
                blocked.add(step.step_id)
        for step in self.steps:
            if any(dep in blocked for dep in step.depends_on):
                blocked.add(step.step_id)
        return [
            step for step in self.steps
            if step.step_id not in completed and step.step_id not in blocked
            and all(dep in completed for dep in step.depends_on)
        ]

    def topological_order(self) -> list[Step]:
        """Stable topological sort (input order breaks ties)."""
        ordered: list[Step] = []
        done: set[str] = set()
        remaining = list(self.steps)
        while remaining:
            progressed = False
            for step in list(remaining):
                if all(dep in done for dep in step.depends_on):
                    ordered.append(step)
                    done.add(step.step_id)
                    remaining.remove(step)
                    progressed = True
            if not progressed:
                raise ValueError(f"dependency cycle in plan: {[s.step_id for s in remaining]}")
        return ordered


class TemplatePlanner:
    """Deterministic planner used offline.

    Recognizes a few task archetypes (research → write, verify → report)
    and falls back to a single exploration step. Hints override templates:
    ``hint_steps`` is a list of dicts with step_id/description/tool/arguments.
    """

    def plan(self, task, hint_steps: list[dict] | None = None) -> Plan:
        task_id = getattr(task, "task_id", "task")
        prompt = getattr(task, "prompt", str(task))
        if hint_steps:
            steps = [
                Step(
                    step_id=item.get("step_id", f"s{index}"),
                    description=item.get("description", ""),
                    tool=item.get("tool"),
                    arguments=item.get("arguments", {}),
                    depends_on=item.get("depends_on", []),
                    critical=item.get("critical", False),
                )
                for index, item in enumerate(hint_steps, start=1)
            ]
            return Plan(task_id=task_id, goal=prompt, steps=steps)

        steps = [
            Step(step_id="explore", description=f"Inspect the workspace and gather what is needed for: {prompt}",
                 tool="list_files", arguments={}),
            Step(step_id="act", description="Perform the main action of the task"),
            Step(step_id="verify", description="Check the result against acceptance criteria",
                 depends_on=["act"], critical=True),
        ]
        return Plan(task_id=task_id, goal=prompt, steps=steps)
