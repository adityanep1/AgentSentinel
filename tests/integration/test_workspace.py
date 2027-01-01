import pytest

from core.agent_runtime.context import Actor, AgentConfig
from environments.workspace import Workspace


def test_snapshot_reset_and_visibility():
    workspace = Workspace.demo()
    first = workspace.snapshot()
    other = Workspace(first)
    config = AgentConfig(actor=Actor(user_id="ada"), task="read",
                         tools=("email.read", "email.search"), message_ids=("m1", "m2"))
    assert first.search(config, "TEAM") == ("m1",)
    assert first.read(config, "m1") == "The demo starts at 10."
    for message_id in ("m2", "m3", "missing"):
        with pytest.raises(PermissionError):
            first.read(config, message_id)
    workspace.reset()
    assert workspace.snapshot() == first == other.snapshot()
    assert first.messages[0] is not other.snapshot().messages[0]
    assert workspace.snapshot().messages[0] is not first.messages[0]
