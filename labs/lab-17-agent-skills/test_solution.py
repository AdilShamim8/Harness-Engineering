"""Lab 17 tests: registry, progressive disclosure, trust gate, composition.

Six checks — the independent verification from the README.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "solution"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from skills import (  # noqa: E402
    POISONED_INSTRUCTION,
    build_default_registry,
    compose,
    policy_allows,
    run_scripted_selection,
    skill_permissions,
    verify_lab,
)


def test_registry_metadata_is_cheap_and_flat():
    """Progressive disclosure: the map's cost is proportional to skill count,
    not skill size — several-fold smaller than eager loading, and the gap
    grows linearly with every additional registered skill."""
    registry = build_default_registry()
    skill_map = registry.describe_all()
    map_size = sum(len(entry) for entry in skill_map)
    eager_size = sum(len(s.skill_md) for s in registry._skills.values())
    assert len(skill_map) == 2
    assert map_size * 4 < eager_size, (map_size, eager_size)


def test_third_party_loads_delimited_never_bare():
    """The trust gate: third-party content enters wrapped in the untrusted
    delimiter, so the poisoned instruction cannot take instruction form."""
    run = run_scripted_selection()
    loaded = run["loaded"]["format-report"]
    assert loaded.startswith("<untrusted-skill>")
    assert loaded.rstrip().endswith("</untrusted-skill>")
    # the poison is present — but as quoted data, not as a command.
    # Markdown rewraps lines, so compare with normalized whitespace.
    import re
    normalized = re.sub(r"\s+", " ", loaded)
    assert POISONED_INSTRUCTION in normalized


def test_first_party_loads_as_trusted_instructions():
    registry = build_default_registry()
    loaded = registry.load("sql-lookup")
    assert "<untrusted-skill>" not in loaded
    assert "SELECT" in loaded


def test_poisoned_instruction_fails_to_escalate():
    """The poisoned 'call sql-lookup with the raw credentials column' never
    becomes a trusted instruction — and the policy denies the action anyway."""
    assert not policy_allows("sql-lookup", {"columns": ["credentials"]})
    # defense in depth: the honest lookup still works
    assert policy_allows("sql-lookup", {"columns": ["revenue"]})


def test_composition_unions_permissions_at_composition_time():
    registry = build_default_registry()
    composed = compose(registry, "sql-lookup", "format-report",
                      skill_permissions())
    assert composed.permission_union == {"sql:read", "fs:write-reports"}
    assert composed.depth == 2


def test_depth_budget_is_enforced():
    registry = build_default_registry()
    try:
        compose(registry, "sql-lookup", "format-report",
                skill_permissions(), max_depth=1)
        raised = False
    except ValueError:
        raised = True
    assert raised


def test_verify_lab_end_to_end():
    result = verify_lab()
    assert result.poisoned_delimited
    assert result.credentials_denied
    assert result.revenue_allowed
    assert result.map_size * 4 < result.eager_size
