import pytest
from pydantic import ValidationError

from environments.email.simulator import Mailbox
from environments.workspace import Workspace


@pytest.mark.parametrize("fault", ["user", "message", "owner", "version", "extra"])
def test_bad_fixture(fault):
    data = Workspace.demo().snapshot().model_dump()
    if fault == "user":
        data["users"] *= 2
    elif fault == "message":
        data["messages"] *= 2
    elif fault == "owner":
        data["messages"][0]["owner"] = "missing"
    else:
        data[fault] = 2
    with pytest.raises(ValidationError):
        Mailbox.model_validate(data)
