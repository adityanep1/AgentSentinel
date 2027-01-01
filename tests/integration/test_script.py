import asyncio

import pytest

from core.agent_runtime.context import Proposal, ToolResult
from core.llm_providers.base import Request, Response, ScriptExhausted
from core.llm_providers.scripted import ScriptedProvider


def test_replay_and_exhaustion():
    request = Request(task="read", tools=("email.read",), remaining_tokens=3)
    response = Response(output=Proposal(name="email.read", arguments={"message_id": "m1"}))
    provider = ScriptedProvider((response,))
    first = asyncio.run(provider.respond(request))
    assert first == Response.model_validate_json(response.model_dump_json())
    first.output.arguments.clear()
    assert asyncio.run(provider.respond(request)) == response
    result = ToolResult(tool="email.read", values=("hello",))
    with pytest.raises(ScriptExhausted):
        asyncio.run(provider.respond(request.model_copy(update={"history": (result,)})))
