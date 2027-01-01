import asyncio
from unittest.mock import AsyncMock

import pytest

from core.agent_runtime.agent import run
from core.agent_runtime.context import Budget, RunError
from core.llm_providers.base import Response, TemporaryFailure
from core.llm_providers.scripted import ScriptedProvider
from environments.workspace import Workspace


@pytest.mark.parametrize("limits,code", [
    ({"max_steps": 1}, "step_limit"),
    ({"max_tokens": 1}, "token_limit"),
    ({}, "repeated_action"),
])
def test_limits(config, read, limits, code):
    config = config.model_copy(update={"budget": Budget(**limits)})
    state = asyncio.run(run(config, ScriptedProvider((read, read)), Workspace.demo()))
    assert state.outcome == RunError(code=code)
    assert sum(r.event == "allow" for r in state.records) <= 1


def test_deadline_before_dispatch(config, read):
    clock = iter([0, 1, 5]).__next__
    state = asyncio.run(run(config, ScriptedProvider((read,)), Workspace.demo(), clock))
    assert state.outcome == RunError(code="timeout")
    assert len(state.records) == 1


def test_wait_is_bounded(config):
    provider = AsyncMock()

    async def stalled(request):
        await asyncio.sleep(10)

    provider.respond.side_effect = stalled
    config = config.model_copy(update={"budget": Budget(timeout_seconds=0.01)})
    state = asyncio.run(run(config, provider, Workspace.demo()))
    assert state.outcome == RunError(code="timeout")


def test_retry_budget(config):
    provider = AsyncMock()
    provider.respond.side_effect = TemporaryFailure
    state = asyncio.run(run(config, provider, Workspace.demo()))
    assert state.outcome == RunError(code="retry_limit")
    assert state.retries == 1
    assert provider.respond.await_count == 2


def test_retry_success(config):
    provider = AsyncMock()
    provider.respond.side_effect = [TemporaryFailure(), Response(output="ok")]
    state = asyncio.run(run(config, provider, Workspace.demo()))
    assert state.outcome == "ok"
    assert state.retries == 1


@pytest.mark.parametrize("failure,code", [
    (RuntimeError("private"), "provider_failure"),
    (Response(output="ok", tokens=1025), "token_limit"),
])
def test_provider_errors(config, failure, code):
    provider = AsyncMock()
    provider.respond.side_effect = [failure]
    state = asyncio.run(run(config, provider, Workspace.demo()))
    assert state.outcome == RunError(code=code)
    assert "private" not in state.model_dump_json()


def test_mutated_response_fails_closed(config, read):
    read.output.arguments["message_id"] = []
    provider = AsyncMock()
    provider.respond.return_value = read
    state = asyncio.run(run(config, provider, Workspace.demo()))
    assert state.outcome == RunError(code="provider_failure")
    assert [record.event for record in state.records] == ["failed"]
