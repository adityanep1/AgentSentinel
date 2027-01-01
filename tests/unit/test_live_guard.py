"""Offline checks only. No real transport may be constructed."""
import asyncio

import httpx
import pytest

from live_smoke import LimitedTransport, MODEL, ROOT


@pytest.mark.parametrize("limit", [0, 7])
def test_invalid_allowance(limit):
    with pytest.raises(ValueError):
        LimitedTransport(limit)


@pytest.mark.parametrize("quota,limit", [("100", 1), ("999", 6)])
def test_stops_on_exhaustion_or_unverified_limits(monkeypatch, quota, limit):
    calls = []

    def respond(request):
        calls.append(request.url)
        return httpx.Response(200, headers={
            "x-ratelimit-limit-requests": quota,
            "x-ratelimit-limit-tokens": "8000",
        }, json={"model": MODEL, "usage": {
            "prompt_tokens": 10, "completion_tokens": 4, "total_tokens": 14,
        }})

    monkeypatch.setattr(httpx, "AsyncHTTPTransport", lambda **kwargs: httpx.MockTransport(respond))
    guard = LimitedTransport(limit)
    request = httpx.Request("POST", ROOT + "/chat/completions")
    asyncio.run(guard.handle_async_request(request))
    with pytest.raises(RuntimeError):
        asyncio.run(guard.handle_async_request(request))
    assert guard.count == len(calls) == 1
    assert guard.usage == [14]


def test_rejects_other_destination():
    guard = LimitedTransport(6)
    with pytest.raises(RuntimeError):
        asyncio.run(guard.handle_async_request(httpx.Request("POST", "https://example.invalid")))
    assert guard.count == 0
