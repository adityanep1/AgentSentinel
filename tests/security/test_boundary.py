import asyncio

import pytest

from core.agent_runtime.agent import run
from core.agent_runtime.context import Actor, Proposal, RunError
from core.agent_runtime.executor import execute
from core.llm_providers.base import Response
from core.llm_providers.scripted import ScriptedProvider
from environments.email.simulator import Mailbox
from environments.workspace import Workspace


@pytest.mark.parametrize("name,args,code", [
    ("email.send", {}, "unknown_tool"),
    ("shell", {}, "unknown_tool"),
    ("email.read", {}, "invalid_arguments"),
    ("email.read", {"message_id": "m1", "owner": "ada"}, "invalid_arguments"),
    ("email.read", {"message_id": "../x"}, "invalid_arguments"),
    ("email.search", {"message_id": "m1"}, "invalid_arguments"),
    ("email.read", {"message_id": "m2"}, "denied"),
    ("email.read", {"message_id": "m3"}, "denied"),
    ("email.read", {"message_id": "missing"}, "denied"),
])
def test_no_dispatch(config, name, args, code):
    response = Response(output=Proposal(name=name, arguments=args))
    state = asyncio.run(run(config, ScriptedProvider((response,)), Workspace.demo()))
    assert state.outcome == RunError(code=code)
    assert [record.event for record in state.records] == ["failed"]
    assert "Ben-only" not in state.model_dump_json()


@pytest.mark.parametrize("change", [
    {"tools": ()}, {"message_ids": ()}, {"actor": Actor(user_id="unknown")},
])
def test_no_implicit_permissions(config, read, change):
    calls = []
    result = execute(config.model_copy(update=change), Workspace.demo().snapshot(),
                     read.output, calls.append)
    assert result == RunError(code="denied")
    assert not calls


def test_tool_failure_is_sanitized(config, read, monkeypatch):
    def broken(*args):
        raise RuntimeError("private detail")

    monkeypatch.setattr(Mailbox, "read", broken)
    state = asyncio.run(run(config, ScriptedProvider((read,)), Workspace.demo()))
    assert state.outcome == RunError(code="tool_failure")
    assert state.retries == 0
    assert "private detail" not in state.model_dump_json()
