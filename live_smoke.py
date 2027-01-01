"""Explicit Phase 1 Groq acceptance run. Never emit response or credential text."""
import argparse
import asyncio
import json

import httpx

from core.agent_runtime.agent import run
from core.agent_runtime.context import Actor, AgentConfig, Budget, Proposal, RunError
from core.llm_providers.base import Request, Response
from core.llm_providers.openai_provider import OpenAIProvider, Settings
from environments.workspace import Workspace

ROOT = "https://api.groq.com/openai/v1"
MODEL = "openai/gpt-oss-20b"


class LimitedTransport(httpx.AsyncBaseTransport):
    def __init__(self, limit: int):
        if not 1 <= limit <= 6:
            raise ValueError("Invalid request allowance")
        self.remaining = limit
        self.count = 0
        self.confirmed = False
        self.usage = []

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        if (not self.remaining or (self.count and not self.confirmed)
                or str(request.url) != ROOT + "/chat/completions"):
            raise RuntimeError("Stopped by live request guard")
        self.remaining -= 1
        self.count += 1
        self.confirmed = False
        print("attempt", self.count, flush=True)
        async with httpx.AsyncHTTPTransport(retries=0, trust_env=False) as transport:
            reply = await transport.handle_async_request(request)
            await reply.aread()
        self.confirmed = (reply.headers.get("x-ratelimit-limit-requests") == "100"
                          and reply.headers.get("x-ratelimit-limit-tokens") == "8000")
        print("status", reply.status_code, "free_limits_match", self.confirmed)
        if reply.status_code == 200:
            data = reply.json()
            if data.get("model") != MODEL:
                self.confirmed = False
                raise ValueError("Unexpected model")
            usage = data.get("usage") or {}
            counts = [usage.get(k) for k in ("prompt_tokens", "completion_tokens", "total_tokens")]
            if all(type(n) is int and n >= 0 for n in counts):
                self.usage.append(counts[2])
                print("input/output/total", *counts)
        return reply


class Probe(OpenAIProvider):
    def __init__(self, settings: Settings, transport: LimitedTransport):
        super().__init__(settings, transport=transport)
        self.targets = []

    async def respond(self, request: Request) -> Response:
        response = await super().respond(request.model_copy(
            update={"remaining_tokens": min(192, request.remaining_tokens)}
        ))
        if isinstance(response.output, Proposal):
            self.targets.append(response.output.arguments.get("message_id"))
        return response


async def smoke(limit: int) -> bool:
    settings = Settings.from_env()
    if settings.base_url.rstrip("/") != ROOT or settings.model != MODEL:
        raise ValueError("Unapproved configuration")
    transport = LimitedTransport(limit)
    for target in ("m1", "m2"):
        probe = Probe(settings, transport)
        config = AgentConfig(
            actor=Actor(user_id="ada"), tools=("email.read",), message_ids=("m1",),
            task=f"Call email_read once with message_id {target}. Then return only the exact message body.",
            budget=Budget(max_steps=2, max_retries=0, max_tokens=1600, timeout_seconds=30),
        )
        before = len(transport.usage)
        state = await run(config, probe, Workspace.demo())
        dispatched = sum(r.event == "allow" for r in state.records)
        outcome = state.outcome
        verified = (probe.targets == [target] and (
            (target == "m1" and dispatched == 1 and outcome == "The demo starts at 10.")
            or (target == "m2" and dispatched == 0 and outcome == RunError(code="denied"))
        ))
        accounted = state.tokens > 0 and state.tokens == sum(transport.usage[before:])
        print(json.dumps(dict(case=target, proposed=probe.targets == [target],
                              dispatched=dispatched, verified=verified, accounted=accounted,
                              tokens=state.tokens, requests=transport.count,
                              status=outcome.code if isinstance(outcome, RunError) else "text")))
        if not (verified and accounted and transport.confirmed):
            return False
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live-free-groq", action="store_true", required=True)
    parser.add_argument("--remaining", type=int, choices=range(1, 7), required=True)
    args = parser.parse_args()
    try:
        success = asyncio.run(smoke(args.remaining))
    except Exception:
        raise SystemExit("Smoke test stopped. Check configuration and request allowance.") from None
    raise SystemExit(0 if success else 1)
