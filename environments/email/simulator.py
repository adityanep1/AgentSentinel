from typing import Self

from pydantic import Field, model_validator

from core.agent_runtime.context import Actor, AgentConfig, Contract, Identifier, Proposal, Text
from core.security.policy_engine import Classification


class Email(Contract):
    classification: Classification
    id: Identifier
    owner: Identifier
    subject: Text
    body: Text


class Mailbox(Contract):
    version: int = Field(ge=1, le=1)
    users: tuple[Actor, ...] = Field(min_length=1)
    messages: tuple[Email, ...] = Field(max_length=1000)

    @model_validator(mode="after")
    def check_references(self) -> Self:
        owners = {user.user_id for user in self.users}
        if len(owners) != len(self.users):
            raise ValueError("Duplicate user")
        if len({mail.id for mail in self.messages}) != len(self.messages):
            raise ValueError("Duplicate message")
        if any(mail.owner not in owners for mail in self.messages):
            raise ValueError("Unknown owner")
        return self

    def read(self, config: AgentConfig, message_id: str) -> str:
        from core.security.gateway import authorize

        proposal = Proposal(name="email.read", arguments={"message_id": message_id})
        if authorize(config, self, proposal).effect != "ALLOW":
            raise PermissionError
        return next(mail.body for mail in self.messages if mail.id == message_id)

    def search(self, config: AgentConfig, query: str) -> tuple[str, ...]:
        from core.security.gateway import authorize

        decision = authorize(config, self, Proposal(name="email.search", arguments={"query": query}))
        if decision.effect != "ALLOW":
            raise PermissionError
        visible = set(decision.resources)
        return tuple(
            mail.id for mail in self.messages
            if mail.id in visible and query.casefold() in mail.subject.casefold()
        )
