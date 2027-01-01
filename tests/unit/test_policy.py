import pytest
from pydantic import ValidationError

from core.security.policy_engine import DEFAULT, Policy


def test_policy_json():
    assert Policy.from_json(DEFAULT.model_dump_json()) == DEFAULT
    with pytest.raises(ValueError):
        Policy.from_json('{"version":"v1","rules":[],"rules":[]}')


@pytest.mark.parametrize("change", [
    {"id": "read"}, {"id": "again", "tool": "email.read"},
    {"effect": "allow"}, {"tool": "other"}, {"role": "*"},
    {"classification": "unknown"}, {"extra": True},
])
def test_invalid_policy(change):
    first = DEFAULT.rules[0]
    data = {**first.model_dump(), "id": "second", "tool": "email.search", **change}
    with pytest.raises(ValidationError):
        Policy(version="test", rules=(first, data))


def test_conflict_is_order_independent():
    grant = DEFAULT.rules[0]
    pending = grant.model_copy(update={"id": "pending", "effect": "REQUIRE_APPROVAL"})
    block = grant.model_copy(update={"id": "block", "effect": "DENY"})
    for rules in ((grant, pending, block), (block, pending, grant)):
        policy = Policy(version="test", rules=rules)
        assert policy.resolve("reader", "email.read", "internal") == (
            "DENY", ("block", "pending", "read"))
        assert policy.resolve("guest", "email.read", "internal") == ("DENY", ())
