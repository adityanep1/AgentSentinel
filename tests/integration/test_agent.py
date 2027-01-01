import asyncio
import json

from core.agent_runtime.agent import run
from core.agent_runtime.context import Proposal
from core.llm_providers.base import Response
from core.llm_providers.scripted import ScriptedProvider
from environments.workspace import Workspace
from main import main


def test_context_and_replay(config, read):
    class InspectProvider(ScriptedProvider):
        async def respond(self, request):
            if len(request.history) == 1:
                assert request.history[0].values == ("m1",)
            if len(request.history) == 2:
                assert request.history[-1].values == ("The demo starts at 10.",)
            return await super().respond(request)

    search = Proposal(name="email.search", arguments={"query": "team"})
    provider = InspectProvider((Response(output=search), read, Response(output="done")))
    workspace = Workspace.demo()
    first = asyncio.run(run(config, provider, workspace))
    assert first == asyncio.run(run(config, provider, workspace))
    assert first.outcome == "done"
    assert first.tokens == 3
    assert "The demo" not in first.model_dump_json()


def test_cli(capsys):
    assert main() == 0
    data = json.loads(capsys.readouterr().out)
    assert data["outcome"] == "Read complete."
    assert data["records"][0]["tool"] == "email.read"
