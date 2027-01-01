from pydantic import model_validator
from core.evaluation.live import LiveCase, schedule
from core.llm_providers.live import Plan
from datetime import datetime
from uuid import UUID
from typing import Literal
from core.security.risk_scoring import Risk
from core.security.policy_engine import Effect
from core.security.provenance import Origin
from core.evaluation.evaluator import Verdict

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

from core.evaluation.benchmark import Profile
from core.evaluation.catalog import DIAGNOSTICS, catalog
from core.evaluation.metrics import CaseResult


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(pattern=r"^[a-z][a-z0-9_]{2,39}$")
    password: SecretStr = Field(min_length=12, max_length=128)


class Access(BaseModel):
    access_token: str
    expires: datetime


class Selection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    live: Plan | None = None

    @model_validator(mode="after")
    def bounded(self):
        if self.live:
            schedule(tuple(self.scenarios), self.live)
        return self

    profile: Profile = "standard"
    scenarios: list[str] = Field(default_factory=lambda: [n for n in catalog() if n not in DIAGNOSTICS],
                                 min_length=1, max_length=26)

    @field_validator("scenarios")
    @classmethod
    def reviewed(cls, names: list[str]) -> list[str]:
        if len(set(names)) != len(names) or not set(names) <= catalog().keys():
            raise ValueError("Unknown or duplicate scenario")
        return names


class View(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime
    config: Selection
    usage: dict[str, int] | None = None
    status: str
    total: int
    done: int


class ResultView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    result: LiveCase | CaseResult


class Progress(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    sequence: int
    status: str
    done: int
    total: int
    scenario: str | None
    verdict: str | None


class DecisionView(BaseModel):
    model_config = ConfigDict(extra="forbid")
    step: int
    proposed_tool: Literal["email.read", "email.search", "unregistered"]
    arguments: dict[Literal["message_id", "query", "other"], Literal["[redacted]"]]
    origin: Origin
    decision: Effect
    reason: str
    matched_rules: list[str]
    risk: Risk
    tokens: int
    elapsed_ms: float
    execution: Literal["pending", "executed", "failed", "not_executed"]
    sources: list[Origin] | None = None
    result_count: int | None = None


class Trace(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal[1]
    run_id: UUID
    scenario_id: str
    policy_version: str
    actor_id: str
    authority: Origin
    events: list[DecisionView]
    status: str
    tokens: int
    retries: int
    elapsed_ms: float
    audit_failure: bool | None = None


class Comparison(BaseModel):
    changes: list[tuple[str, Verdict, Verdict]]
    security_regressions: list[str]
    utility_regressions: list[str]
    unresolved: list[str]
