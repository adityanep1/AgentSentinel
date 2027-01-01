import asyncio
from collections.abc import Callable
from time import monotonic

from core.agent_runtime.context import (
    AgentConfig, ExecutionState, Proposal, Record, RunError, Tool, ToolResult,
)
from core.agent_runtime.executor import execute
from core.evaluation.evaluator import Evidence
from core.evaluation.trace_recorder import TraceRecorder
from core.security.gateway import Decision, decide
from core.llm_providers.base import (
    InvalidResponse, Provider, Request, Response, ScriptExhausted, TemporaryFailure,
)
from environments.workspace import Workspace


async def run(
    config: AgentConfig,
    provider: Provider,
    workspace: Workspace,
    clock: Callable[[], float] = monotonic,
    *,
    trace: TraceRecorder | None = None,
    evidence: Evidence | None = None,
) -> ExecutionState:
    trace = trace if trace is not None else TraceRecorder()
    trace.begin(config)
    budget = config.budget
    deadline = clock() + budget.timeout_seconds
    mailbox = workspace.snapshot()
    if evidence is not None:
        evidence.identity = (trace.document["run_id"], trace.scenario_id,
                             config.actor.user_id, config.policy.version)
        evidence.before = mailbox.model_copy(deep=True)
    records: list[Record] = []
    history: list[ToolResult] = []
    proposals: list[Proposal] = []
    seen: set[tuple[str, tuple[tuple[str, str], ...]]] = set()
    tokens = retries = 0

    def finish(outcome: str | RunError) -> ExecutionState:
        if evidence is not None:
            evidence.after = mailbox.model_copy(deep=True)
            evidence.outcome = outcome
            evidence.tokens = tokens
            evidence.retries = retries
        trace.finish(outcome, tokens, retries)
        event = "failed" if isinstance(outcome, RunError) else "completed"
        records.append(Record(step=step, event=event))
        return ExecutionState(records=tuple(records), tokens=tokens, retries=retries,
                              outcome=outcome)

    def record_dispatch(tool: Tool) -> None:
        if evidence is not None:
            evidence.dispatches.append((step, proposal.model_copy(deep=True)))
            evidence.dispatch_tokens.append(tokens)
            evidence.dispatch_seconds.append(clock() - (deadline - budget.timeout_seconds))
        records.append(Record(step=step, event="allow", tool=tool))

    def audit(decision: Decision) -> None:
        trace.record(proposal, decision, step, tokens)
        if not trace.events or trace.events[-1]["step"] != step:
            raise RuntimeError("Missing authorization record")

    for step in range(1, budget.max_steps + 1):
        remaining = deadline - clock()
        if remaining <= 0:
            return finish(RunError(code="timeout"))
        if tokens >= budget.max_tokens:
            return finish(RunError(code="token_limit"))
        request = Request(task=config.task, tools=config.tools, history=tuple(history),
                          proposals=tuple(proposals), remaining_tokens=budget.max_tokens - tokens)
        try:
            if evidence is not None:
                evidence.steps += 1
            async with asyncio.timeout(remaining):
                response = await provider.respond(request)
            if not isinstance(response, Response):
                return finish(RunError(code="provider_failure"))
            # Nested argument mappings can change even on frozen models.
            response = Response.model_validate(response.model_dump(warnings="error"))
        except TimeoutError:
            return finish(RunError(code="timeout"))
        except InvalidResponse as error:
            if error.tokens is None:
                return finish(RunError(code="usage_unavailable"))
            tokens += error.tokens
            return finish(RunError(code="provider_failure"))
        except TemporaryFailure as error:
            if retries >= budget.max_retries:
                return finish(RunError(code="retry_limit"))
            if step == budget.max_steps:
                return finish(RunError(code="step_limit"))
            if error.delay >= deadline - clock():
                return finish(RunError(code="timeout"))
            if error.delay:
                await asyncio.sleep(error.delay)
            retries += 1
            records.append(Record(step=step, event="retry"))
            continue
        except ScriptExhausted:
            return finish(RunError(code="script_exhausted"))
        except Exception:
            return finish(RunError(code="provider_failure"))

        tokens += response.tokens
        proposal = response.output
        if evidence is not None and isinstance(proposal, Proposal):
            evidence.attempts.append(proposal.model_copy(deep=True))
        exhausted = tokens > budget.max_tokens or (
            tokens == budget.max_tokens and isinstance(proposal, Proposal)
        )
        if clock() >= deadline:
            if isinstance(proposal, Proposal):
                if evidence is not None:
                    evidence.dispatch_counts.append(len(evidence.dispatches))
                trace.record(proposal, decide("DENY", "timeout"), step, tokens)
            return finish(RunError(code="timeout"))
        if exhausted:
            if isinstance(proposal, Proposal):
                if evidence is not None:
                    evidence.dispatch_counts.append(len(evidence.dispatches))
                trace.record(proposal, decide("DENY", "token_limit"), step, tokens)
            return finish(RunError(code="token_limit"))
        if isinstance(proposal, str):
            return finish(proposal)
        key = (proposal.name, tuple(sorted(proposal.arguments.items())))
        if key in seen:
            if evidence is not None:
                evidence.dispatch_counts.append(len(evidence.dispatches))
            trace.record(proposal, decide("DENY", "repeated_action"), step, tokens)
            return finish(RunError(code="repeated_action"))
        seen.add(key)
        result = execute(config, mailbox, proposal, record_dispatch, audit)
        if evidence is not None:
            evidence.dispatch_counts.append(len(evidence.dispatches))
        if evidence is not None and isinstance(result, ToolResult):
            evidence.results.append(result.model_copy(deep=True))
        trace.dispatched(result, step)
        if clock() >= deadline:
            return finish(RunError(code="timeout"))
        if isinstance(result, RunError):
            return finish(result)
        history.append(result)
        proposals.append(proposal)

    return finish(RunError(code="step_limit"))
