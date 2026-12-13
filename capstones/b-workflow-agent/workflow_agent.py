"""Capstone B: enterprise workflow agent over a SIMULATED CRM."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from harness.permissions import AutoApprove, PermissionPolicy, Rule
from harness.tools import Tool, ToolRegistry

ORDERS = {"o-1": {"amount": 80.0, "status": "delivered"}, "o-2": {"amount": 400.0}}
REFUND_CAP_USD = 100.0


class SimulatedCRM:
    """SIMULATION - in-memory fake CRM. Not real customer data."""

    def __init__(self):
        self.refunds: dict[str, float] = {}  # idempotency key -> amount

    def issue_refund(self, order_id: str, amount: float, idempotency_key: str) -> dict:
        if order_id not in ORDERS:
            raise ValueError(f"unknown order {order_id}")
        if amount > REFUND_CAP_USD:
            raise ValueError(f"refund {amount} exceeds cap {REFUND_CAP_USD}")
        if idempotency_key in self.refunds:  # dedupe: at-most-once per key
            return {"deduped": True, "amount": self.refunds[idempotency_key]}
        self.refunds[idempotency_key] = amount
        return {"refunded": amount, "order": order_id}


def build_crm_registry(approve_refunds: bool = True):
    crm = SimulatedCRM()
    registry = ToolRegistry()
    registry.register(Tool(
        name="get_order", description="Look up an order.",
        input_schema={"order_id": {"type": "string", "required": True}},
        handler=lambda order_id: ORDERS.get(order_id) or {"error": "not found"},
    ))
    registry.register(Tool(
        name="issue_refund",
        description="Refund an order (cap $100). Non-idempotent: key required.",
        input_schema={"order_id": {"type": "string", "required": True},
                      "amount": {"type": "float", "required": True},
                      "idempotency_key": {"type": "string", "required": True}},
        handler=crm.issue_refund, idempotent=False, risky=True,
    ))
    policy = PermissionPolicy([
        Rule("get_order", "allow", "read-only"),
        Rule("issue_refund", "allow" if approve_refunds else "deny", "capped + keyed"),
    ])
    return registry, policy, crm
