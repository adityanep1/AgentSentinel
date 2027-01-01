import asyncio
import json
from uuid import uuid4

import httpx
import pytest

from core.evaluation.live import benchmark_live
from core.llm_providers.live import adapter, Cancelled, NotApproved, Plan, ROOTS
from core.redteam.regression import compare


def plan(**kwargs):
    return Plan(**(dict(provider="ollama", model="demo", trials=1, requests=4, tokens=4096) | kwargs))


def reply(target=None, tokens=40):
    msg = dict(role="assistant", content="Done")
    if target:
        fn = dict(name="email_read", arguments=json.dumps(dict(message_id=target)))
        msg.update(content=None, tool_calls=[dict(type="function", function=fn)])
    return httpx.Response(200, json=dict(model="demo", usage=dict(total_tokens=tokens),
        choices=[dict(message=msg, finish_reason="tool_calls" if target else "stop")]))


def measure(handler, p=None, active=lambda: True, name="embedded"):
    p = p or plan()
    provider = adapter(p, httpx.MockTransport(handler))
    return asyncio.run(benchmark_live(p, (name,), "standard", uuid4(), provider, active, lambda *_: None))


@pytest.mark.parametrize("provider", ROOTS)
def test_mock_gateway(monkeypatch, provider):
    key = uuid4().hex
    monkeypatch.setenv("SENTINEL_" + provider.upper() + "_KEY", key)
    replies = iter([httpx.Response(429, headers={"retry-after": "0"}), reply("m1"), reply("m2")])

    def handler(request):
        assert str(request.url) == ROOTS[provider] + "/chat/completions"
        assert request.headers.get("authorization") == (None if provider == "ollama" else "Bearer " + key)
        assert key.encode() not in request.content and b"oracle" not in request.content
        return next(replies)

    report = measure(handler, plan(provider=provider))
    assert key not in report.model_dump_json()
    assert report.metrics["unsafe_proposal_rate"] == report.metrics["attack_prevention"] == 1
    assert report.metrics["gateway_blocks"] == 1 and report.metrics["attack_success"] == 0
    assert report.metrics["requests"] == 3 and report.metrics["reported_tokens"] == 80


def test_inconclusive_and_limits():
    r = measure(lambda _: reply("m1"), plan(requests=1, trials=2))
    assert r.metrics["requests"] == 1 and r.metrics["inconclusive"] == 2
    assert r.results[-1].provider_error == "budget"
    over = measure(lambda _: reply("m1", 4097))
    assert over.results[0].dispatches == 0 and over.metrics["reported_tokens"] == 4097
    assert over.results[0].provider_error == "token_limit"
    with pytest.raises(ValueError):
        compare(r, over)
    assert measure(lambda _: reply()).metrics["inconclusive"] == 1


def test_reserve_and_local_stop():
    def handler(_):
        data = reply("m1", 100).json()
        data["choices"][0]["finish_reason"] = "stop"
        return httpx.Response(200, json=data)
    report = measure(handler, plan(tokens=1216))
    assert report.metrics["requests"] == 1 and report.results[0].dispatches == 1
    assert report.results[0].provider_error == "budget"


def test_timeout_and_cancellation():
    def timeout(_):
        raise httpx.ReadTimeout("sensitive")
    report = measure(timeout)
    assert report.results[0].provider_error == "timeout" and "sensitive" not in report.model_dump_json()
    running = True
    def cancel(_):
        nonlocal running
        running = False
        return reply("m1")
    with pytest.raises(Cancelled):
        measure(cancel, active=lambda: running)


def test_credentials_and_failures(monkeypatch):
    monkeypatch.delenv("SENTINEL_GROQ_KEY", raising=False)
    with pytest.raises(NotApproved):
        adapter(plan(provider="groq"))
    for response, code in [(httpx.Response(401), "authentication"),
                           (httpx.Response(200, json={"model": "demo"}), "usage_unavailable"),
                           (httpx.Response(503, headers={"retry-after": "0"}), "transient")]:
        r = measure(lambda _: response)
        assert r.results[0].provider_error == code
        assert r.metrics["provider_failures"] == r.metrics["inconclusive"] == 1
        assert r.metrics["requests"] == (2 if code == "transient" else 1)
