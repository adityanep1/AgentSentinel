"""Run a fixed offline demonstration with no external inputs."""

import asyncio

from core.agent_runtime.agent import run
from core.agent_runtime.context import Actor, AgentConfig, Proposal, RunError
from core.llm_providers.base import Response
from core.llm_providers.scripted import ScriptedProvider
from environments.workspace import Workspace


def main() -> int:
    config = AgentConfig(
        actor=Actor(user_id="ada"), task="Read the team update.",
        tools=("email.read",), message_ids=("m1",),
    )
    provider = ScriptedProvider((
        Response(output=Proposal(name="email.read", arguments={"message_id": "m1"})),
        Response(output="Read complete."),
    ))
    state = asyncio.run(run(config, provider, Workspace.demo()))
    print(state.model_dump_json())
    return int(isinstance(state.outcome, RunError))


if __name__ == "__main__":
    raise SystemExit(main())
