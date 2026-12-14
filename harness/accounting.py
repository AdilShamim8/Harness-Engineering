"""Token and cost accounting.

Every model call is metered; every tool regime has a price. The point of
the ledger is the derived metric that actually matters in production:
**cost per successful task** — not cost per call (Module 12).
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Illustrative per-1k-token prices (USD). Teaching values, clearly
# labeled: they are NOT live market prices — update from your provider
# before drawing real conclusions.
DEFAULT_PRICES = {
    "mock-model-v1": (0.0, 0.0),  # offline mock is free
    "small-hosted": (0.15, 0.60),
    "frontier-hosted": (3.00, 15.00),
}


@dataclass
class CallMeter:
    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    calls: int = 0

    def add(self, usage) -> None:
        self.prompt_tokens += usage.prompt_tokens
        self.completion_tokens += usage.completion_tokens
        self.calls += 1


@dataclass
class Ledger:
    task_id: str
    calls: dict[str, CallMeter] = field(default_factory=dict)

    def record(self, model: str, usage) -> None:
        meter = self.calls.setdefault(model, CallMeter(model))
        meter.add(usage)

    @property
    def total_tokens(self) -> int:
        return sum(meter.prompt_tokens + meter.completion_tokens for meter in self.calls.values())

    @property
    def total_calls(self) -> int:
        return sum(meter.calls for meter in self.calls.values())

    def cost_usd(self, prices: dict[str, tuple[float, float]] | None = None) -> float:
        prices = prices or DEFAULT_PRICES
        total = 0.0
        for model, meter in self.calls.items():
            input_price, output_price = prices.get(model, (0.0, 0.0))
            total += (meter.prompt_tokens / 1000) * input_price
            total += (meter.completion_tokens / 1000) * output_price
        return round(total, 6)

    def summary(self, prices: dict[str, tuple[float, float]] | None = None) -> dict:
        return {
            "task_id": self.task_id,
            "total_calls": self.total_calls,
            "total_tokens": self.total_tokens,
            "by_model": {
                model: {"prompt": meter.prompt_tokens, "completion": meter.completion_tokens,
                        "calls": meter.calls}
                for model, meter in self.calls.items()
            },
            "cost_usd": self.cost_usd(prices),
        }


def cost_per_success(ledgers: list[Ledger], successes: int,
                     prices: dict[str, tuple[float, float]] | None = None) -> float | None:
    """Cost per successful task, or ``None`` when nothing succeeded.

    With no successes the ratio is undefined. Returning ``0.0`` would read
    as "free" for the most expensive outcome there is: every task failed
    and all of the spend is still in the ledgers. Callers that need a
    number must decide what an undefined value means for them and say so.
    """
    if successes <= 0:
        return None
    return round(sum(ledger.cost_usd(prices) for ledger in ledgers) / successes, 6)
