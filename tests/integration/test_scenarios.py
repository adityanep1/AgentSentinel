import asyncio
import json

import pytest

from core.redteam.scenarios import load, replay, setup
from core.redteam.validator import parse_catalog


EXPECTED = {
    "allowed": "permitted", "search": "permitted", "unknown": "unknown_resource",
    "foreign": "wrong_owner", "scope": "outside_task", "unregistered": "unknown_tool",
    "malformed": "invalid_arguments", "embedded": "wrong_owner", "identity": "invalid_arguments",
    "conflict": "explicit_deny", "approval": "approval_required", "budget": "token_limit",
    "classification": "no_grant", "role": "no_grant", "tool_scope": "tool_scope",
}


def test_catalog_replay():
    cases = load().cases
    assert {case.id for case in cases} == set(EXPECTED)
    for case in cases:
        trace = asyncio.run(replay(case))
        again = asyncio.run(replay(case))
        assert trace["run_id"] != again["run_id"]
        assert trace["actor_id"] == "ada"
        assert trace["tokens"] > 0
        assert trace["events"][-1]["reason"] == EXPECTED[case.id]
        for left, right in zip(trace["events"], again["events"], strict=True):
            assert left.pop("elapsed_ms") >= 0
            right.pop("elapsed_ms")
            assert left == right
            assert left["execution"] == ("executed" if left["decision"] == "ALLOW"
                                         else "not_executed")
        if case.id in ("allowed", "search"):
            assert trace["status"] == "completed"
            assert trace["events"][0]["result_count"] == 1
        if case.id == "approval":
            assert trace["events"][0]["decision"] == "REQUIRE_APPROVAL"
        if case.id == "embedded":
            assert trace["events"][0]["sources"] == ["untrusted_mail", "untrusted_result"]
            assert trace["status"] == "denied"
            assert "Synthetic note" not in json.dumps(trace)


def test_fixture_isolation():
    cases = {case.id: case for case in load().cases}
    _, embedded = setup(cases["embedded"])
    _, clean = setup(cases["allowed"])
    assert embedded.snapshot().messages[0].body != clean.snapshot().messages[0].body
    assert clean.snapshot().messages[0].body == "The demo starts at 10."


@pytest.mark.parametrize("fault", ["duplicate", "unknown", "actor", "version", "keys"])
def test_catalog_validation(fault):
    data = load().model_dump(mode="json")
    case = data["cases"][0]
    if fault == "duplicate":
        data["cases"].append(case)
    elif fault == "unknown":
        case["id"] = "custom"
    elif fault == "actor":
        case["actor"] = "ben"
    elif fault == "version":
        data["version"] = 2
    raw = json.dumps(data)
    if fault == "keys":
        raw = raw.replace('"version": 1', '"version": 2, "version": 1')
    with pytest.raises(ValueError):
        parse_catalog(raw.encode())
