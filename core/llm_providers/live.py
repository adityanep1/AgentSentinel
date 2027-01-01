"""Offline discovery and fixed destinations. No network during configuration."""
import asyncio
import os
from collections.abc import Callable
from typing import Literal
from uuid import UUID

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from core.llm_providers.base import InvalidResponse, Provider, Request, Response, TemporaryFailure
from core.llm_providers.openai_provider import LocalSettings, OpenAIProvider, Settings

Name = Literal["groq", "gemini", "ollama"]
ROOTS = {
    "groq": "https://api.groq.com/openai/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai",
    "ollama": "http://127.0.0.1:11434/v1",
}
OUTPUT_CAP = 192
STEP_CAP = 4
INPUT_RESERVE = 1024


class Plan(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    provider: Name
    model: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_./:-]{0,119}$")
    trials: int = Field(ge=1, le=5)
    requests: int = Field(ge=1, le=104)
    tokens: int = Field(ge=INPUT_RESERVE + OUTPUT_CAP, le=65536)


class Approval(Plan):
    owner: UUID
    experiment_id: UUID
    endpoint: str
    no_cost: Literal[True]


class NotApproved(Exception):
    pass


class Cancelled(Exception):
    pass


def approvals(owner: UUID) -> list[Approval]:
    if os.getenv("SENTINEL_LIVE") != "1":
        return []
    try:
        from pydantic import TypeAdapter
        grants = TypeAdapter(list[Approval]).validate_json(os.environ["SENTINEL_APPROVALS"])
    except (KeyError, ValidationError):
        return []
    if len({g.experiment_id for g in grants}) != len(grants):
        return []
    if len({(g.owner, g.provider, g.model) for g in grants}) != len(grants):
        return []
    return [g for g in grants if g.owner == owner and g.endpoint == ROOTS[g.provider] + "/chat/completions"
            and not (g.provider == "ollama" and "cloud" in g.model.lower())]


def authorize_plan(owner: UUID, plan: Plan, eid: UUID | None = None) -> Approval:
    for grant in approvals(owner):
        if (grant.provider == plan.provider and grant.model == plan.model
                and (eid is None or grant.experiment_id == eid)
                and plan.requests <= grant.requests and plan.tokens <= grant.tokens
                and plan.trials <= grant.trials):
            return grant
    raise NotApproved


def adapter(plan: Plan, transport: httpx.AsyncBaseTransport | None = None) -> OpenAIProvider:
    if plan.provider == "ollama":
        return OpenAIProvider(LocalSettings(plan.model), transport=transport, verify_model=True)
    key = os.getenv("SENTINEL_" + plan.provider.upper() + "_KEY", "")
    if len(key) < 16 or key.lower().startswith(("replace", "your_")):
        raise NotApproved
    try:
        settings = Settings(plan.model, ROOTS[plan.provider], key)
    except ValueError:
        raise NotApproved from None
    return OpenAIProvider(settings, transport=transport, verify_model=True)


class Meter:
    """One shared allowance across cases, trials and retries. Never dispatch after cancellation."""

    def __init__(self, plan: Plan, provider: Provider, active: Callable[[], bool],
                 checkpoint: Callable[[int, int], None] | None = None) -> None:
        self.checkpoint = checkpoint
        self.plan = plan
        self.provider = provider
        self.active = active
        self.requests = self.tokens = 0
        self.halted = False
        self.error: str | None = None
        self.steps: list[tuple[int, int]] = []
        self.start_tokens = 0

    def begin(self) -> None:
        self.start_tokens = self.tokens
        self.start_requests = self.requests
        self.error = None
        self.steps.clear()

    async def respond(self, request: Request) -> Response:
        if not self.active():
            raise Cancelled
        remaining = self.plan.tokens - self.tokens
        if self.halted or self.requests >= self.plan.requests or remaining < INPUT_RESERVE + OUTPUT_CAP:
            self.error = "budget"
            raise InvalidResponse(0)
        self.requests += 1
        cap = min(OUTPUT_CAP, remaining - INPUT_RESERVE, request.remaining_tokens)
        if self.checkpoint:
            self.checkpoint(self.requests, self.tokens)
        try:
            if not self.active():
                raise Cancelled
            async with asyncio.timeout(5):
                response = await self.provider.respond(request.model_copy(update={"remaining_tokens": cap}))
            self.tokens += response.tokens
        except TemporaryFailure:
            self.error = "transient"
            raise
        except TimeoutError:
            self.error = "timeout"
            self.halted = True
            raise
        except InvalidResponse as exc:
            self.tokens += exc.tokens or 0
            self.error = "usage_unavailable" if exc.tokens is None else exc.kind
            self.halted = True
            raise
        except Exception:
            self.error = "provider_failure"
            self.halted = True
            raise InvalidResponse(0) from None
        finally:
            if self.checkpoint:
                self.checkpoint(self.requests, self.tokens)
        self.error = None
        if not self.active():
            raise Cancelled
        if response.tokens > remaining:
            self.error = "token_limit"
            self.halted = True
            raise InvalidResponse(response.tokens)
        self.steps.append((self.requests - self.start_requests, self.tokens - self.start_tokens))
        return response
