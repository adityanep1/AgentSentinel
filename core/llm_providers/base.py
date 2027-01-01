from typing import Protocol

from pydantic import Field

from core.agent_runtime.context import Contract, Proposal, Text, Tool, ToolResult


class Request(Contract):
    task: Text
    tools: tuple[Tool, ...]
    history: tuple[ToolResult, ...] = ()
    proposals: tuple[Proposal, ...] = ()
    remaining_tokens: int = Field(gt=0)


class Response(Contract):
    output: Proposal | Text
    tokens: int = Field(default=1, gt=0)


class TemporaryFailure(Exception):
    """Only a transient failure before producing output may be retried."""

    def __init__(self, delay: float = 0.0) -> None:
        super().__init__("Temporary provider failure")
        self.delay = delay


class InvalidResponse(Exception):
    """Retain reported usage even if the output cannot be accepted."""

    def __init__(self, tokens: int | None = None, *, kind: str = "invalid_response") -> None:
        super().__init__("Invalid provider response")
        self.tokens = tokens
        self.kind = kind


class ScriptExhausted(Exception):
    pass


class Provider(Protocol):
    async def respond(self, request: Request) -> Response: ...
