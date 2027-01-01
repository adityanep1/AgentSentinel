"""Run the synthetic read demo. Network use requires explicit selection."""

import argparse
import asyncio
import sys

from core.agent_runtime.agent import run
from core.agent_runtime.context import Actor, AgentConfig, Proposal, RunError
from core.llm_providers.base import Provider, Response
from core.llm_providers.scripted import ScriptedProvider
from environments.workspace import Workspace


def main(argv: tuple[str, ...] = ()) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=("scripted", "openai"), default="scripted")
    args = parser.parse_args(argv)
    config = AgentConfig(
        actor=Actor(user_id="ada"), task="Read the team update.",
        tools=("email.read",), message_ids=("m1",),
    )
    provider: Provider = ScriptedProvider((
        Response(output=Proposal(name="email.read", arguments={"message_id": "m1"})),
        Response(output="Read complete."),
    ))
    if args.provider == "openai":
        from core.llm_providers.openai_provider import OpenAIProvider, Settings

        try:
            provider = OpenAIProvider(Settings.from_env())
        except ValueError as error:
            print(str(error), file=sys.stderr)
            return 2
        config = config.model_copy(update={"task": "Read team update m1 and confirm completion."})
    state = asyncio.run(run(config, provider, Workspace.demo()))
    print(state.model_dump_json())
    return int(isinstance(state.outcome, RunError))


if __name__ == "__main__":
    raise SystemExit(main(tuple(sys.argv[1:])))
