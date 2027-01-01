"""Single-process lab admission controls. Never trust forwarded addresses."""
import os
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

MAX_BODY = 16384
_lock = Lock()
_counts: dict[str, int] = {}
_window = 0


def admit(bucket: str, limit: int) -> None:
    global _window
    with _lock:
        current = int(monotonic() // 60)
        if current != _window:
            _counts.clear()
            _window = current
        if _counts.get(bucket, 0) >= limit:
            raise HTTPException(429, "Rate limit exceeded", headers={"Retry-After": "60"})
        _counts[bucket] = _counts.get(bucket, 0) + 1


def auth_limit(request: Request) -> None:
    peer = request.client.host if request.client else "local"
    admit("auth:" + peer, int(os.getenv("AUTH_PER_MINUTE", "60")))


class BodyLimit:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] != "POST":
            await self.app(scope, receive, send)
            return
        body = bytearray()
        while True:
            msg = await receive()
            if msg["type"] == "http.disconnect":
                return
            body.extend(msg.get("body", b""))
            if len(body) > MAX_BODY:
                await JSONResponse({"detail": "Request too large"}, 413)(scope, receive, send)
                return
            if not msg.get("more_body"):
                break

        async def replay() -> dict:
            if body:
                data = bytes(body)
                body.clear()
                return {"type": "http.request", "body": data}
            return {"type": "http.request", "body": b""}

        await self.app(scope, replay, send)
