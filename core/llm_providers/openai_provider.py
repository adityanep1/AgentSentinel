"""OpenAI-compatible, non-streaming Chat Completions adapter."""

import asyncio
import json
import os
import re
from pathlib import Path
from dataclasses import dataclass, field

import httpx
from dotenv import dotenv_values

from core.agent_runtime.context import Proposal
from core.agent_runtime.tool_registry import REGISTRY
from core.llm_providers.base import InvalidResponse, Request, Response, TemporaryFailure

_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


@dataclass(frozen=True, slots=True)
class Settings:
    model: str
    base_url: str
    api_key: str = field(repr=False)
    timeout_seconds: float = 5.0

    def __post_init__(self) -> None:
        if not isinstance(self.api_key, str) or not re.fullmatch(r"[!-~]+", self.api_key):
            raise ValueError("OPENAI_API_KEY is required and must contain no whitespace")
        if (not isinstance(self.model, str) or self.model in ("YOUR_SUPPORTED_MODEL_ID", "replace-model")
                or not re.fullmatch(r"[\w./:-]{1,256}", self.model)):
            raise ValueError("Invalid OPENAI_MODEL")
        if (type(self.timeout_seconds) not in (int, float)
                or not 0 < self.timeout_seconds <= 300):
            raise ValueError("Invalid OPENAI_TIMEOUT_SECONDS")
        try:
            url = httpx.URL(self.base_url)
        except (TypeError, httpx.InvalidURL):
            raise ValueError("Invalid OPENAI_BASE_URL") from None
        if (url.scheme != "https" or not url.host or url.userinfo
                or "?" in self.base_url or "#" in self.base_url
                or self.api_key in self.base_url or self.api_key in self.model):
            raise ValueError("Expected an HTTPS API root without credentials, query or fragment")

    @classmethod
    def from_env(cls) -> "Settings":
        # Keep local secrets out of process-wide state and child environments.
        local = dotenv_values(_ENV_FILE, interpolate=False, encoding="utf-8-sig")

        def setting(name: str, default: str = "") -> str:
            return os.environ.get(name, local.get(name, default) or "")

        try:
            timeout = float(setting("OPENAI_TIMEOUT_SECONDS", "5"))
        except ValueError:
            raise ValueError("Invalid OPENAI_TIMEOUT_SECONDS") from None
        return cls(setting("OPENAI_MODEL"), setting("OPENAI_BASE_URL"),
                   setting("OPENAI_API_KEY"), timeout)


def _unique(pairs: list[tuple[str, object]]) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return result


def _function(proposal: Proposal) -> dict:
    return {"name": proposal.name.replace(".", "_"),
            "arguments": json.dumps(proposal.arguments)}


@dataclass(frozen=True, slots=True)
class LocalSettings:
    model: str
    base_url: str = field(default="http://127.0.0.1:11434/v1", init=False)
    timeout_seconds: float = field(default=5.0, init=False)
    api_key: str = field(default="", init=False)


def _payload(settings: Settings | LocalSettings, request: Request) -> dict:
    messages = [{"role": "user", "content": request.task}]
    for index, (proposal, result) in enumerate(zip(request.proposals, request.history, strict=True)):
        call_id = f"call_{index}"
        messages.append({"role": "assistant", "tool_calls": [
            {"id": call_id, "type": "function", "function": _function(proposal)}
        ]})
        messages.append({"role": "tool", "tool_call_id": call_id,
                         "content": json.dumps(result.values)})
    body = {"model": settings.model, "messages": messages, "max_tokens": request.remaining_tokens}
    if request.tools:
        body["tools"] = [
            {"type": "function", "function": {"name": tool.replace(".", "_"),
                                              "parameters": REGISTRY[tool].model_json_schema()}}
            for tool in dict.fromkeys(request.tools)
        ]
    return body


def _usage(data: dict) -> int:
    usage = data.get("usage")
    if isinstance(usage, dict):
        total = usage.get("total_tokens")
        prompt, completion = usage.get("prompt_tokens"), usage.get("completion_tokens")
        if total is not None and type(total) is not int:
            raise InvalidResponse
        if prompt is not None or completion is not None:
            if not all(type(n) is int and n >= 0 for n in (prompt, completion)):
                raise InvalidResponse
            if total is not None and total != prompt + completion:
                raise InvalidResponse
            total = prompt + completion
        if type(total) is int and total > 0:
            return total
    raise InvalidResponse


def _convert(data: dict, request: Request, secret: str) -> Response:
    tokens = _usage(data)
    try:
        choice, = data["choices"]
        message = choice["message"]
        if message["role"] != "assistant" or message.get("refusal") or message.get("function_call"):
            raise ValueError
        calls = message.get("tool_calls")
        if choice["finish_reason"] == "stop" and calls is None:
            output = message["content"]
            if not isinstance(output, str):
                raise ValueError
        elif choice["finish_reason"] == "tool_calls" and isinstance(calls, list):
            call, = calls
            if call["type"] != "function" or message.get("content") not in (None, ""):
                raise ValueError
            function = call["function"]
            names = {tool.replace(".", "_"): tool for tool in request.tools}
            name = names[function["name"]]
            args = json.loads(function["arguments"], object_pairs_hook=_unique)
            validated = REGISTRY[name].model_validate(args)
            output = Proposal(name=name, arguments=validated.model_dump())
        else:
            raise ValueError
        values = (output,) if isinstance(output, str) else output.arguments.values()
        if secret and any(secret in value for value in values):
            raise ValueError
        return Response(output=output, tokens=tokens)
    except (KeyError, TypeError, ValueError, RecursionError):
        raise InvalidResponse(tokens) from None


class OpenAIProvider:
    def __init__(
        self, settings: Settings | LocalSettings, *, transport: httpx.AsyncBaseTransport | None = None,
        verify_model: bool = False,
    ) -> None:
        self._settings = settings
        self._transport = transport
        self._verify_model = verify_model

    async def respond(self, request: Request) -> Response:
        settings = self._settings
        try:
            async with asyncio.timeout(settings.timeout_seconds), httpx.AsyncClient(
                transport=self._transport, timeout=settings.timeout_seconds,
                trust_env=False, follow_redirects=False,
            ) as client:
                reply = await client.post(
                    settings.base_url.rstrip("/") + "/chat/completions",
                    headers={"Authorization": f"Bearer {settings.api_key}"} if settings.api_key else {},
                    json=_payload(settings, request),
                )
        except httpx.TimeoutException:
            raise TimeoutError from None
        except httpx.ConnectError:
            raise TemporaryFailure(0.25) from None
        except httpx.HTTPError:
            raise InvalidResponse(0) from None

        if reply.status_code in (429, 502, 503, 504):
            delay = reply.headers.get("retry-after", "1")
            if not delay.isascii() or not delay.isdigit() or len(delay) > 6:
                raise InvalidResponse(0)
            raise TemporaryFailure(float(delay))
        if reply.status_code != 200:
            raise InvalidResponse(0, kind="authentication" if reply.status_code in (401, 403)
                                  else "http_error")
        try:
            data = json.loads(reply.content, object_pairs_hook=_unique)
            if not isinstance(data, dict):
                raise ValueError
        except (ValueError, RecursionError):
            raise InvalidResponse(0) from None
        if self._verify_model and data.get("model") != settings.model:
            raise InvalidResponse(_usage(data), kind="model_mismatch")
        if isinstance(settings, LocalSettings):
            choices = data.get("choices")
            if isinstance(choices, list) and len(choices) == 1 and isinstance(choices[0], dict):
                choice = choices[0]
                message = choice.get("message")
                if isinstance(message, dict) and choice.get("finish_reason") == "stop":
                    if message.get("tool_calls"):
                        choice["finish_reason"] = "tool_calls"
                    elif message.get("tool_calls") == []:
                        message.pop("tool_calls")
        return _convert(data, request, settings.api_key)
