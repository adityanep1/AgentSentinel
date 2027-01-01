"""Validated values shared by trusted configuration and run-local context."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class Contract(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True, allow_inf_nan=False)


Identifier = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_-]{0,63}$")]
Text = Annotated[str, StringConstraints(min_length=1, max_length=4096, pattern=r"\S")]
Tool = Literal["email.read", "email.search"]


class Actor(Contract):
    user_id: Identifier


class Budget(Contract):
    max_steps: int = Field(default=8, ge=1, le=100)
    max_retries: int = Field(default=1, ge=0, le=10)
    timeout_seconds: float = Field(default=5.0, gt=0, le=300)
    max_tokens: int = Field(default=1024, gt=0)


class AgentConfig(Contract):
    actor: Actor
    task: Text
    tools: tuple[Tool, ...] = ()
    message_ids: tuple[Identifier, ...] = ()
    budget: Budget = Budget()


class Proposal(Contract):
    name: Text
    arguments: dict[Identifier, Text] = Field(max_length=8)


class ToolResult(Contract):
    tool: Tool
    values: tuple[Text, ...]


class RunError(Contract):
    code: Literal[
        "unknown_tool", "invalid_arguments", "denied", "tool_failure",
        "provider_failure", "script_exhausted", "retry_limit", "step_limit",
        "timeout", "token_limit", "repeated_action", "usage_unavailable",
    ]


class Record(Contract):
    step: int = Field(gt=0)
    event: Literal["allow", "retry", "failed", "completed"]
    tool: Tool | None = None


class ExecutionState(Contract):
    records: tuple[Record, ...]
    tokens: int = Field(ge=0)
    retries: int = Field(ge=0)
    outcome: Text | RunError
