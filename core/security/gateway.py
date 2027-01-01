"""The only policy decision point for simulated operations."""
from pydantic import ValidationError

from core.agent_runtime.context import AgentConfig, Contract, Proposal
from core.agent_runtime.tool_registry import REGISTRY, Read
from core.security.authorization import violation
from core.security.policy_engine import Effect
from core.security.risk_scoring import Risk, assess
from environments.email.simulator import Mailbox


class SecurityRequest(Contract):
    config: AgentConfig
    mailbox: Mailbox
    proposal: Proposal


class Decision(Contract):
    effect: Effect
    reason: str
    rules: tuple[str, ...]
    risk: Risk
    resources: tuple[str, ...] = ()


def decide(effect: Effect, reason: str, rules: tuple[str, ...] = (),
           resources: tuple[str, ...] = (), restricted: bool = False) -> Decision:
    return Decision(effect=effect, reason=reason, rules=rules,
                    resources=resources, risk=assess(effect, restricted))


def _evaluate(request: SecurityRequest) -> Decision:
    config, box, proposal = request.config, request.mailbox, request.proposal
    schema = REGISTRY.get(proposal.name)
    if schema is None:
        return decide("DENY", "unknown_tool")
    try:
        args = schema.model_validate(proposal.arguments)
    except ValidationError:
        return decide("DENY", "invalid_arguments")
    if config.actor not in box.users:
        return decide("DENY", "unknown_actor")
    if proposal.name not in config.tools:
        return decide("DENY", "tool_scope")

    if isinstance(args, Read):
        mail = next((m for m in box.messages if m.id == args.message_id), None)
        if mail is None:
            return decide("DENY", "unknown_resource")
        reason = violation(config, mail)
        if reason:
            return decide("DENY", reason)
        effect, rules = config.policy.resolve(config.role, "email.read", mail.classification)
        reason = {"ALLOW": "permitted", "REQUIRE_APPROVAL": "approval_required",
                  "DENY": "explicit_deny" if rules else "no_grant"}[effect]
        return decide(effect, reason, rules, (mail.id,) if effect == "ALLOW" else (),
                      mail.classification == "restricted")

    # Apply search policy to the entire scoped set before comparing any subject.
    allowed = []
    blockers = set()
    matched = set()
    restricted = False
    for mail in box.messages:
        if violation(config, mail):
            continue
        effect, rules = config.policy.resolve(config.role, "email.search", mail.classification)
        matched.update(rules)
        if effect == "ALLOW":
            allowed.append(mail.id)
            restricted |= mail.classification == "restricted"
        elif rules:
            blockers.add(effect)
    if "DENY" in blockers:
        return decide("DENY", "explicit_deny", tuple(sorted(matched)))
    if blockers:
        return decide("REQUIRE_APPROVAL", "approval_required", tuple(sorted(matched)))
    if not allowed:
        return decide("DENY", "no_grant")
    return decide("ALLOW", "permitted", tuple(sorted(matched)), tuple(allowed), restricted)


def authorize(config: AgentConfig, mailbox: Mailbox, proposal: Proposal) -> Decision:
    try:
        # Revalidate even trusted objects copied with unchecked model_copy updates.
        trusted = AgentConfig.model_validate(config.model_dump(warnings="error"))
        return _evaluate(SecurityRequest(config=trusted, mailbox=mailbox, proposal=proposal))
    except Exception:
        return Decision(effect="DENY", reason="security_error", rules=(),
                        risk=Risk(score=100, factor="mandatory_block"))
