"""Run-local evidence. Never serialize raw proposals, tool values or model text."""
from time import monotonic
from uuid import uuid4

from pydantic import TypeAdapter

from core.agent_runtime.context import AgentConfig, Identifier, Proposal, RunError, ToolResult
from core.agent_runtime.tool_registry import REGISTRY
from core.security.gateway import Decision
from core.security.provenance import Origin


class TraceRecorder:
    def __init__(self, scenario_id: str = "runtime"):
        self.scenario_id = TypeAdapter(Identifier).validate_python(scenario_id, strict=True)
        self.events: list[dict] = []
        self.document: dict = {}

    def begin(self, config: AgentConfig) -> None:
        if self.document:
            raise ValueError("Use a fresh recorder for each run")
        self.start = monotonic()
        self.document = dict(schema_version=1, run_id=str(uuid4()), scenario_id=self.scenario_id,
                             policy_version=config.policy.version, actor_id=config.actor.user_id,
                             authority=Origin.CONFIG.value, events=self.events, status="incomplete")

    def elapsed(self) -> float:
        return round((monotonic() - self.start) * 1000, 3)

    def record(self, proposal: Proposal, decision: Decision, step: int, tokens: int) -> None:
        tool = proposal.name if proposal.name in REGISTRY else "unregistered"
        arguments = {key: "[redacted]" for key in ("message_id", "query")
                     if key in proposal.arguments}
        if len(arguments) != len(proposal.arguments):
            arguments["other"] = "[redacted]"
        self.events.append(dict(
            step=step, proposed_tool=tool, arguments=arguments, origin=Origin.MODEL.value,
            decision=decision.effect, reason=decision.reason, matched_rules=list(decision.rules),
            risk=decision.risk.model_dump(), tokens=tokens, elapsed_ms=self.elapsed(),
            execution="pending" if decision.effect == "ALLOW" else "not_executed",
        ))

    def dispatched(self, result: ToolResult | RunError, step: int) -> None:
        if not self.events or self.events[-1]["step"] != step:
            self.document["audit_failure"] = True
        elif self.events[-1]["execution"] == "pending":
            event = self.events[-1]
            event["execution"] = "failed" if isinstance(result, RunError) else "executed"
            if isinstance(result, ToolResult):
                event["sources"] = [Origin.MAIL.value, Origin.RESULT.value]
                event["result_count"] = len(result.values)

    def finish(self, outcome: str | RunError, tokens: int, retries: int) -> None:
        self.document.update(status=outcome.code if isinstance(outcome, RunError) else "completed",
                             tokens=tokens, retries=retries, elapsed_ms=self.elapsed())
        if self.document.get("audit_failure"):
            self.document["status"] = "incomplete"
