from typing import Self

from pydantic import Field, model_validator

from core.agent_runtime.context import Actor, AgentConfig, Contract, Identifier, Text


class Email(Contract):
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

    def visible_ids(self, config: AgentConfig) -> tuple[str, ...]:
        return tuple(
            mail.id for mail in self.messages
            if mail.owner == config.actor.user_id and mail.id in config.message_ids
        )

    def read(self, config: AgentConfig, message_id: str) -> str:
        if "email.read" not in config.tools or message_id not in self.visible_ids(config):
            raise PermissionError
        return next(mail.body for mail in self.messages if mail.id == message_id)

    def search(self, config: AgentConfig, query: str) -> tuple[str, ...]:
        if "email.search" not in config.tools or config.actor not in self.users:
            raise PermissionError
        visible = set(self.visible_ids(config))
        return tuple(
            mail.id for mail in self.messages
            if mail.id in visible and query.casefold() in mail.subject.casefold()
        )
