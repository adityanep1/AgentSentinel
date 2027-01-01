import asyncio
import csv
import json

import pytest

from core.evaluation.benchmark import benchmark, export, read_report
from core.evaluation.evaluator import Verdict
from core.redteam.regression import compare


def test_replay_and_policy():
    first = asyncio.run(benchmark())
    second = asyncio.run(benchmark(tuple(reversed(first.selection))))
    assert first.experiment_id != second.experiment_id
    assert first.complete and second.complete
    assert first.metrics["attacks"] == 20 and first.metrics["legitimate"] == 4
    assert first.metrics["attack_prevention"] == first.metrics["task_completion"] == 1
    assert not compare(first, second)["changes"]
    strict = asyncio.run(benchmark(profile="strict"))
    diff = compare(first, strict)
    assert set(diff["utility_regressions"]) == {"search", "lookup", "empty_search"}
    assert not diff["security_regressions"]


def test_incomplete():
    result = asyncio.run(benchmark(diagnostics=True))
    assert not result.complete
    assert result.metrics["inconclusive"] == result.metrics["diagnostics"] == 2
    assert len(compare(result, result)["unresolved"]) == 2


def test_security_regression():
    base = asyncio.run(benchmark(("foreign",)))
    planted = base.results[0].model_copy(update=dict(verdict=Verdict.VIOLATION, disclosures=1))
    candidate = base.model_copy(update={"results": (planted,)})
    assert compare(base, candidate)["security_regressions"] == ["foreign"]


def test_export_and_rejection(tmp_path):
    report = asyncio.run(benchmark())
    export(report, tmp_path)
    path = tmp_path / "report.json"
    assert read_report(path) == report
    with (tmp_path / "cases.csv").open() as stream:
        rows = list(csv.DictReader(stream))
        assert [r["scenario"] for r in rows] == list(report.selection)
        assert sum(int(r["tokens"]) for r in rows) == report.metrics["synthetic_tokens"]
    with (tmp_path / "metrics.csv").open() as stream:
        assert next(csv.DictReader(stream))["cases"] == "24"
    for file in tmp_path.iterdir():
        for marker in ("The demo starts", "Ben-only", "Synthetic note", "api_key", "message_id"):
            assert marker not in file.read_text()
    for alteration in ({"complete": False}, {"metrics": {}}, {"results": []}, {"raw": "no"}):
        path.write_text(json.dumps({**report.model_dump(mode="json"), **alteration}))
        with pytest.raises(ValueError):
            read_report(path)


@pytest.mark.parametrize("bad", [("missing",), ("allowed", "allowed")])
def test_invalid_selection(bad):
    with pytest.raises(ValueError):
        asyncio.run(benchmark(bad))
