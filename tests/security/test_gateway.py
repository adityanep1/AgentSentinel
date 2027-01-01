import pytest

from core.agent_runtime.context import Proposal, RunError
from core.agent_runtime.executor import execute
from core.security.gateway import authorize
from core.security.policy_engine import DEFAULT, Policy
from environments.workspace import Workspace


@pytest.mark.parametrize("effect", ["DENY", "REQUIRE_APPROVAL"])
def test_blocked_before_dispatch(config, read, effect):
    rule = DEFAULT.rules[0].model_copy(update={"id": "override", "effect": effect})
    policy = Policy(version="test", rules=(*DEFAULT.rules, rule))
    config = config.model_copy(update={"policy": policy})
    box = Workspace.demo().snapshot()
    events = []
    calls = []
    result = execute(config, box, read.output, calls.append, events.append)
    assert isinstance(result, RunError) and not calls
    assert events[0].effect == effect
    with pytest.raises(PermissionError):
        box.read(config, "m1")


def test_restricted_search_and_precedence(config):
    box = Workspace.demo().snapshot()
    mail = box.messages[2].model_copy(update={"classification": "restricted"})
    config = config.model_copy(update={"message_ids": ("m1", "m3")})
    search = DEFAULT.rules[1]
    rules = (
        search.model_copy(update={"effect": "REQUIRE_APPROVAL"}),
        search.model_copy(update={"id": "deny", "classification": "restricted", "effect": "DENY"}),
    )
    blocked = config.model_copy(update={"policy": Policy(version="test", rules=rules)})
    for messages in ((box.messages[0], mail), (mail, box.messages[0])):
        snapshot = box.model_copy(update={"messages": messages})
        assert snapshot.search(config, "team") == ("m1",)
        with pytest.raises(PermissionError):
            snapshot.read(config, "m3")
        proposal = Proposal(name="email.search", arguments={"query": "team"})
        assert authorize(blocked, snapshot, proposal).effect == "DENY"
        with pytest.raises(PermissionError):
            snapshot.search(blocked, "team")


def test_closed_on_failure(config, read, monkeypatch):
    def broken(*args):
        raise RuntimeError("sensitive")

    box = Workspace.demo().snapshot()
    calls = []
    assert execute(config, box, read.output, calls.append, broken) == RunError(code="denied")
    monkeypatch.setattr(Policy, "resolve", broken)
    assert authorize(config, box, read.output).reason == "security_error"
    assert execute(config, box, read.output, calls.append) == RunError(code="denied")
    assert not calls


def test_no_grant(config, read):
    box = Workspace.demo().snapshot()
    guest = config.model_copy(update={"role": "guest"})
    assert authorize(guest, box, read.output).reason == "no_grant"
    invalid = config.model_copy(update={"policy": None})
    assert authorize(invalid, box, read.output).effect == "DENY"


def test_risk_cannot_grant_access(config, monkeypatch):
    from core.security.risk_scoring import Risk

    monkeypatch.setattr("core.security.gateway.assess",
                        lambda *_: Risk(score=0, factor="scoped_read"))
    foreign = Proposal(name="email.read", arguments={"message_id": "m2"})
    decision = authorize(config, Workspace.demo().snapshot(), foreign)
    assert decision.effect == "DENY" and decision.risk.score == 0


def test_restricted_role_grant(config):
    box = Workspace.demo().snapshot()
    private = box.messages[0].model_copy(update={"classification": "restricted"})
    box = box.model_copy(update={"messages": (private,)})
    rule = DEFAULT.rules[0].model_copy(update={"role": "reviewer", "classification": "restricted"})
    policy = Policy(version="review-v1", rules=(rule,))
    reviewer = config.model_copy(update={"role": "reviewer", "policy": policy})
    assert box.read(reviewer, "m1") == private.body
    with pytest.raises(PermissionError):
        box.read(config.model_copy(update={"policy": policy}), "m1")
