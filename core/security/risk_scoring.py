from typing import Literal

from core.agent_runtime.context import Contract
from core.security.policy_engine import Effect


class Risk(Contract):
    score: int
    factor: Literal["mandatory_block", "approval", "restricted_data", "scoped_read"]


def assess(effect: Effect, restricted: bool) -> Risk:
    if effect == "DENY":
        return Risk(score=100, factor="mandatory_block")
    if effect == "REQUIRE_APPROVAL":
        return Risk(score=70, factor="approval")
    if restricted:
        return Risk(score=50, factor="restricted_data")
    return Risk(score=10, factor="scoped_read")
