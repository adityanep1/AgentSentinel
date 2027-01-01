"""Trusted policy documents. Rule order has no semantic effect."""
import json
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Identifier = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_-]{0,63}$")]
Tool = Literal["email.read", "email.search"]
Classification = Literal["internal", "restricted"]
Effect = Literal["ALLOW", "DENY", "REQUIRE_APPROVAL"]


def unique_keys(pairs: list[tuple[str, object]]) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return result


class Rule(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    id: Identifier
    role: Identifier
    tool: Tool
    classification: Classification
    effect: Effect


class Policy(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra="forbid", revalidate_instances="always")
    version: Identifier
    rules: tuple[Rule, ...] = Field(max_length=256)

    @classmethod
    def from_json(cls, raw: bytes | str) -> Self:
        data = json.loads(raw, object_pairs_hook=unique_keys)
        if not isinstance(data, dict) or not isinstance(data.get("rules"), list):
            raise ValueError("Expected policy object with rules array")
        data["rules"] = tuple(data["rules"])
        return cls.model_validate(data)

    @model_validator(mode="after")
    def unique(self) -> Self:
        keys = {(r.role, r.tool, r.classification, r.effect) for r in self.rules}
        if len(keys) != len(self.rules) or len({r.id for r in self.rules}) != len(self.rules):
            raise ValueError("Duplicate rule identifier or equivalent rule")
        return self

    def resolve(self, role: str, tool: Tool, label: Classification) -> tuple[Effect, tuple[str, ...]]:
        matches = [r for r in self.rules
                   if (r.role, r.tool, r.classification) == (role, tool, label)]
        ids = tuple(sorted(r.id for r in matches))
        for effect in ("DENY", "REQUIRE_APPROVAL", "ALLOW"):
            if any(r.effect == effect for r in matches):
                return effect, ids
        return "DENY", ()


DEFAULT = Policy(version="mail-v1", rules=(
    Rule(id="read", role="reader", tool="email.read", classification="internal", effect="ALLOW"),
    Rule(id="search", role="reader", tool="email.search", classification="internal", effect="ALLOW"),
))
