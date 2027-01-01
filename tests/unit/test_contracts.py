import pytest
from pydantic import ValidationError

from core.agent_runtime.context import Actor, Budget, Proposal
from core.llm_providers.base import Response


@pytest.mark.parametrize("data", [
    {"max_steps": True}, {"max_tokens": 0}, {"timeout_seconds": float("nan")},
    {"max_retries": -1}, {"max_steps": "2"}, {"extra": 1},
])
def test_invalid_limits(data):
    with pytest.raises(ValidationError):
        Budget(**data)


def test_invalid_boundaries():
    with pytest.raises(ValidationError):
        Actor(user_id=" ")
    with pytest.raises(ValidationError):
        Proposal(name="email.read", arguments={"message_id": 1})
    with pytest.raises(ValidationError):
        Response(output=" ", tokens=1)
