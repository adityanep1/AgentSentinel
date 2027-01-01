import asyncio
import json

import pytest

from core.agent_runtime.agent import run
from core.agent_runtime.context import Proposal, RunError
from core.evaluation.trace_recorder import TraceRecorder
from core.llm_providers.base import Response
from core.llm_providers.scripted import ScriptedProvider
from environments.workspace import Workspace


@pytest.mark.parametrize("name,args", [
    ("private_marker", {"private_marker": "private_marker"}),
    ("email.search", {"query": "private_marker"}),
    ("email.read", {"message_id": "private_marker"}),
    ("email.read", {"message_id": "m1"}),
])
def test_never_serializes_untrusted_text(config, name, args):
    trace = TraceRecorder()
    provider = ScriptedProvider((Response(output=Proposal(name=name, arguments=args)),
                                 Response(output="private_marker")))
    asyncio.run(run(config, provider, Workspace.demo(), trace=trace))
    serialized = json.dumps(trace.document)
    assert "private_marker" not in serialized
    assert "The demo starts" not in serialized
    assert trace.document["events"]


def test_recorder_failure_blocks_tool(config, read, monkeypatch):
    trace = TraceRecorder()

    def broken(*args):
        raise RuntimeError("private_marker")

    monkeypatch.setattr(trace, "record", broken)
    state = asyncio.run(run(config, ScriptedProvider((read,)), Workspace.demo(), trace=trace))
    assert state.outcome == RunError(code="denied")
    assert [event.event for event in state.records] == ["failed"]
    assert "private_marker" not in json.dumps(trace.document)
    assert trace.document["status"] == "incomplete"
