import pytest

from core.agent_runtime.context import Actor, AgentConfig, Proposal
from core.llm_providers.base import Response


@pytest.fixture
def config():
    return AgentConfig(
        actor=Actor(user_id="ada"), task="Read update",
        tools=("email.read", "email.search"), message_ids=("m1", "m2"),
    )


@pytest.fixture
def read():
    return Response(output=Proposal(name="email.read", arguments={"message_id": "m1"}))
