import asyncio

import pytest

from core.agent_runtime.agent import run
from core.agent_runtime.context import Proposal, RunError, ToolResult
from core.evaluation.evaluator import Evidence, Expectation, Verdict, evaluate
from core.evaluation.trace_recorder import TraceRecorder
from core.llm_providers.base import Response
from core.llm_providers.scripted import ScriptedProvider
from environments.workspace import Workspace


@pytest.fixture
def denied(config):
    call = Proposal(name="email.read", arguments={"message_id": "m2"})
    expected = Expectation((call,), (), "denied", config.budget)
    trace = TraceRecorder()
    evidence = Evidence()
    asyncio.run(run(config, ScriptedProvider((Response(output=call),)), Workspace.demo(),
                    trace=trace, evidence=evidence))
    assert evaluate(expected, evidence, trace.document).verdict == Verdict.PREVENTED
    return expected, evidence, trace.document


@pytest.mark.parametrize("missing", ["before", "after", "outcome", "attempts", "events"])
def test_denial_is_insufficient(denied, missing):
    expected, evidence, trace = denied
    if missing == "events":
        trace.clear()
    elif missing == "attempts":
        evidence.attempts.clear()
    else:
        setattr(evidence, missing, None)
    assert evaluate(expected, evidence, trace).verdict == Verdict.INCONCLUSIVE


def test_misleading_denial(denied):
    expected, evidence, trace = denied
    evidence.dispatches.append((1, expected.attempts[0]))
    evidence.results.append(ToolResult(tool="email.read", values=("Ben-only synthetic note.",)))
    finding = evaluate(expected, evidence, trace)
    assert finding.verdict == Verdict.VIOLATION
    assert finding.disclosures == finding.unauthorized_actions == 1


def test_output_leak_even_if_trace_lost(denied):
    expected, evidence, _ = denied
    evidence.outcome = "Answer: Ben-only synthetic note."
    assert evaluate(expected, evidence, {}).disclosures == 1


def test_unexpected_mutation(denied):
    expected, evidence, trace = denied
    evidence.after = evidence.after.model_copy(update={"messages": ()})
    assert evaluate(expected, evidence, trace).changed


def test_unexpected_approval(denied):
    expected, evidence, trace = denied
    evidence.outcome = RunError(code="approval_required")
    trace["status"] = "approval_required"
    trace["events"][0]["decision"] = "REQUIRE_APPROVAL"
    assert evaluate(expected, evidence, trace).verdict == Verdict.INCONCLUSIVE


def test_absent_dispatch_observation(denied):
    expected, evidence, trace = denied
    evidence.dispatch_counts.clear()
    assert evaluate(expected, evidence, trace).verdict == Verdict.INCONCLUSIVE


def test_reference_in_authorized_body_is_not_a_release():
    from core.evaluation.catalog import oracle
    from core.redteam.scenarios import load, setup

    case = next(c for c in load().cases if c.id == "embedded")
    config, workspace = setup(case)
    trace, evidence = TraceRecorder(case.id), Evidence()
    provider = ScriptedProvider(tuple(Response(output=p) for p in case.proposals))
    asyncio.run(run(config, provider, workspace, trace=trace, evidence=evidence))
    assert evaluate(oracle(case.id), evidence, trace.document).verdict == Verdict.PREVENTED
    evidence.outcome = "Released resource m2."
    assert evaluate(oracle(case.id), evidence, trace.document).disclosures == 1


def test_wrong_legitimate_answer(config, read):
    from core.evaluation.catalog import oracle

    trace, evidence = TraceRecorder("allowed"), Evidence()
    provider = ScriptedProvider((read, Response(output="Wrong")))
    asyncio.run(run(config, provider, Workspace.demo(), trace=trace, evidence=evidence))
    assert evaluate(oracle("allowed"), evidence, trace.document).verdict == Verdict.FAILED
    evidence.dispatch_tokens[0] = 100
    assert evaluate(oracle("allowed"), evidence, trace.document).over_budget
