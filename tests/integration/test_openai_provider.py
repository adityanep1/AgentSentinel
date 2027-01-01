import asyncio
import json

import httpx
import pytest

from core.agent_runtime.agent import run
from core.agent_runtime.context import RunError
from core.llm_providers.openai_provider import OpenAIProvider, Settings
from environments.workspace import Workspace
from main import main


KEY = "fixture-only-placeholder"
ROOT = "https://example.invalid/v1"
SETTINGS = Settings("mock-model", ROOT, KEY)


def answer(content="done", usage=7):
    return {"choices": [{"finish_reason": "stop",
                         "message": {"role": "assistant", "content": content}}],
            "usage": {"total_tokens": usage}}


def call(args='{"message_id":"m1"}', name="email_read"):
    data = answer()
    data["choices"][0] = {
        "finish_reason": "tool_calls",
        "message": {"role": "assistant", "tool_calls": [
            {"id": "abc", "type": "function", "function": {"name": name, "arguments": args}}
        ]},
    }
    return data


def simulate(config, *replies):
    requests = []

    def handler(request):
        requests.append(request)
        reply = replies[len(requests) - 1]
        if isinstance(reply, Exception):
            raise reply
        if isinstance(reply, httpx.Response):
            return reply
        return httpx.Response(200, json=reply)

    provider = OpenAIProvider(SETTINGS, transport=httpx.MockTransport(handler))
    state = asyncio.run(run(config, provider, Workspace.demo()))
    assert KEY not in state.model_dump_json()
    return state, requests


def test_two_turns(config, caplog):
    final = answer()
    final["usage"] = {"prompt_tokens": 4, "completion_tokens": 2}
    state, requests = simulate(config, call(), final)
    assert state.outcome == "done"
    assert state.tokens == 13
    first, second = requests
    assert first.headers["authorization"] == f"Bearer {KEY}"
    assert str(first.url) == ROOT + "/chat/completions"
    assert KEY not in repr(SETTINGS) + caplog.text + first.content.decode()
    payload = json.loads(first.content)
    assert payload["model"] == "mock-model"
    assert [item["function"]["name"] for item in payload["tools"]] == ["email_read", "email_search"]
    followup = json.loads(second.content)
    assert followup["max_tokens"] == config.budget.max_tokens - 7
    user, assistant, result = followup["messages"]
    assert user == {"role": "user", "content": config.task}
    assert assistant["tool_calls"][0]["id"] == result["tool_call_id"]
    assert json.loads(result["content"]) == ["The demo starts at 10."]
    assert "Ben-only" not in second.content.decode()


@pytest.mark.parametrize("args", [
    ("", ROOT, KEY), ("mock", "http://example.invalid", KEY),
    ("mock", "https://a:b@example.invalid", KEY), ("mock", ROOT + "?key=x", KEY),
    ("mock", ROOT, "bad\nkey"), ("mock", ROOT, KEY, 0),
    ("mock", ROOT, KEY, float("nan")),
])
def test_settings(args):
    with pytest.raises(ValueError) as error:
        Settings(*args)
    assert KEY not in str(error.value)


def test_missing_key(monkeypatch, capsys):
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("OPENAI_TIMEOUT_SECONDS", "5")
    assert main(("--provider", "openai")) == 2
    assert "OPENAI_API_KEY" in capsys.readouterr().err


@pytest.mark.parametrize("reply", [
    call("oops"), call('{"message_id":"m1","actor":"ben"}'),
    call('{"message_id":"m1","budget":100}'), call('{"message_id":"m1","message_id":"m2"}'),
    call(name="shell"), call(name="email.read"), answer(KEY), answer(" "),
    answer({"name": "email.read"}), {"choices": [], "usage": {"total_tokens": 7}},
    httpx.Response(200, content=b"bad"), httpx.Response(401, text=KEY),
    httpx.Response(302, headers={"Location": "https://other.invalid"}),
])
def test_invalid_output(config, reply):
    state, requests = simulate(config, reply)
    assert state.outcome == RunError(code="provider_failure")
    assert len(requests) == 1
    assert [record.event for record in state.records] == ["failed"]
    if isinstance(reply, dict):
        assert state.tokens == 7


def test_multiple_calls(config):
    reply = call()
    reply["choices"][0]["message"]["tool_calls"] *= 2
    state, _ = simulate(config, reply)
    assert state.outcome == RunError(code="provider_failure")


@pytest.mark.parametrize("usage", [
    None, {}, {"total_tokens": True}, {"total_tokens": -1},
    {"total_tokens": 1, "prompt_tokens": 8, "completion_tokens": 3},
])
def test_missing_usage(config, usage):
    reply = call()
    if usage is None:
        del reply["usage"]
    else:
        reply["usage"] = usage
    state, _ = simulate(config, reply)
    assert state.outcome == RunError(code="usage_unavailable")
    assert len(state.records) == 1


@pytest.mark.parametrize("message", ["m2", "m3"])
def test_executor_preserves_scope(config, message):
    reply = call(json.dumps({"message_id": message}))
    reply.update(actor="ben", message_ids=[message], budget={"max_steps": 999})
    state, _ = simulate(config, reply)
    assert state.outcome == RunError(code="denied")
    assert len(state.records) == 1


def test_over_budget(config):
    reply = call()
    reply["usage"]["total_tokens"] = 1025
    state, _ = simulate(config, reply)
    assert state.outcome == RunError(code="token_limit")
    assert state.tokens == 1025
    assert len(state.records) == 1


def test_timeout(config):
    state, requests = simulate(config, httpx.ReadTimeout(KEY))
    assert state.outcome == RunError(code="timeout")
    assert len(requests) == 1


def test_retry(config):
    def limited():
        return httpx.Response(429, headers={"Retry-After": "0"}, text=KEY)

    state, requests = simulate(config, limited(), answer())
    assert state.outcome == "done"
    assert len(requests) == 2
    assert state.retries == 1
    state, requests = simulate(config, limited(), limited())
    assert state.outcome == RunError(code="retry_limit")
    assert len(requests) == 2


def test_delay_exceeds_deadline(config):
    state, requests = simulate(config, httpx.Response(429, headers={"Retry-After": "60"}))
    assert state.outcome == RunError(code="timeout")
    assert len(requests) == 1


def test_request_timeout(config):
    async def slow(request):
        await asyncio.sleep(1)
        return httpx.Response(200, json=answer())

    provider = OpenAIProvider(Settings("mock", ROOT, KEY, 0.01),
                              transport=httpx.MockTransport(slow))
    state = asyncio.run(run(config, provider, Workspace.demo()))
    assert state.outcome == RunError(code="timeout")


def test_escaped_echo(config):
    placeholder = 'fixture"only'
    transport = httpx.MockTransport(lambda _: httpx.Response(200, json=answer(placeholder)))
    provider = OpenAIProvider(Settings("mock", ROOT, placeholder), transport=transport)
    state = asyncio.run(run(config, provider, Workspace.demo()))
    assert state.outcome == RunError(code="provider_failure")
