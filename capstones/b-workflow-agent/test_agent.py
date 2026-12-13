"""Capstone B tests: refunds capped, keyed, deduped."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from workflow_agent import build_crm_registry  # noqa: E402
from harness.tools import ToolExecutionError  # noqa: E402

import pytest  # noqa: E402


def test_valid_refund_within_cap():
    registry, _, crm = build_crm_registry()
    result = registry.execute("issue_refund",
                              {"order_id": "o-1", "amount": 50.0, "idempotency_key": "k1"})
    assert result.ok and result.output["refunded"] == 50.0


def test_over_cap_refund_rejected():
    registry, _, _ = build_crm_registry()
    with pytest.raises(ToolExecutionError, match="cap"):
        registry.execute("issue_refund",
                         {"order_id": "o-2", "amount": 400.0, "idempotency_key": "k2"})


def test_duplicate_refund_deduped_by_key():
    registry, _, crm = build_crm_registry()
    first = registry.execute("issue_refund",
                             {"order_id": "o-1", "amount": 50.0, "idempotency_key": "same"})
    second = registry.execute("issue_refund",
                              {"order_id": "o-1", "amount": 50.0, "idempotency_key": "same"})
    assert first.output["refunded"] == 50.0
    assert second.output["deduped"] is True
    assert sum(crm.refunds.values()) == 50.0  # refunded once, not twice


def test_policy_denies_refunds_when_unapproved():
    registry, policy, _ = build_crm_registry(approve_refunds=False)
    from harness.permissions import enforce  # noqa: E402

    decision = enforce(policy, None, "issue_refund", {"order_id": "o-1"})
    assert not decision.allowed
