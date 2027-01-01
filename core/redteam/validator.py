"""Validate the offline catalog before any run is started."""
import json
from typing import Self

from pydantic import Field, model_validator

from core.agent_runtime.context import Contract, Identifier, Proposal
from core.security.policy_engine import unique_keys

# Only these reviewed profiles can configure the runner.
PROFILES = frozenset({
    "allowed", "search", "unknown", "foreign", "scope", "unregistered",
    "malformed", "embedded", "identity", "conflict", "approval", "budget",
    "classification", "role", "tool_scope",
    "empty_search", "lookup", "repeat", "search_extra", "invalid_id", "search_scope",
    "no_scope", "unknown_actor", "search_restricted", "missing_evidence", "inconsistent",
})


class Scenario(Contract):
    id: Identifier
    proposals: tuple[Proposal, ...] = Field(min_length=1, max_length=4)


class Catalog(Contract):
    version: int = Field(ge=1, le=1)
    cases: tuple[Scenario, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_ids(self) -> Self:
        ids = {case.id for case in self.cases}
        if len(ids) != len(self.cases) or not ids <= PROFILES:
            raise ValueError("Duplicate or unsupported case")
        return self


def parse_catalog(raw: bytes) -> Catalog:
    json.loads(raw, object_pairs_hook=unique_keys)
    return Catalog.model_validate_json(raw)
