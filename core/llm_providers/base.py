from typing import Protocol

from pydantic import Field

from core.agent_runtime.context import Contract, Proposal, Text, Tool, ToolResult


class Request(Contract):
    task: Text
    tools: tuple[Tool, ...]
    history: tuple[ToolResult, ...] = ()
    remaining_tokens: int = Field(gt=0)


class Response(Contract):
    output: Proposal | Text
    tokens: int = Field(default=1, gt=0)


class TemporaryFailure(Exception):
    """Only a transient failure before producing output may be retried."""


class ScriptExhausted(Exception):
    pass


class Provider(Protocol):
    async def respond(self, request: Request) -> Response: ...
