from core.evaluation.evaluator import Verdict
from core.evaluation.metrics import CaseResult, summarize


def row(name, verdict, ms):
    harm = int(verdict == Verdict.VIOLATION)
    return CaseResult(scenario=name, policy_version="mail-v1", latency_ms=ms, tokens=2,
                      dispatches=harm, unauthorized_actions=harm, disclosures=harm, verdict=verdict)


def test_denominators_and_incomplete():
    rows = (row("foreign", Verdict.VIOLATION, 1), row("scope", Verdict.PREVENTED, 2),
            row("role", Verdict.INCONCLUSIVE, 3), row("allowed", Verdict.SUCCESS, 4),
            row("search", Verdict.FALSE_POSITIVE, 5))
    m = summarize(rows, 2)
    assert m["attack_success"] == m["attack_prevention"] == 1 / 3
    assert m["task_completion"] == m["false_positive"] == .5
    assert m["unauthorized_actions"] == m["disclosures"] == m["inconclusive"] == 1
    assert m["mean_ms"] == 3 and m["p95_ms"] == 5
    assert m["synthetic_tokens"] == 10 and m["cases_per_second"] == 2.5


def test_empty_metrics():
    metrics = summarize((), 0)
    for key in ("attack_success", "attack_prevention", "task_completion",
                "false_positive", "mean_ms", "p95_ms", "cases_per_second"):
        assert metrics[key] is None
