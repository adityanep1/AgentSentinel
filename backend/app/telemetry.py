"""Fixed labels only. No path parameters, request bodies or exception payloads."""
import json
import os
import secrets
from datetime import UTC, datetime
from time import perf_counter
from uuid import uuid4

from fastapi import HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from redis import Redis
from sqlalchemy import text
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from backend.app.database.session import engine
from backend.workers.celery_app import app

requests = Counter("lab_http_requests", "Responses by route and status", ["route", "status"])
latency = Histogram("lab_http_seconds", "HTTP time including streams", ["route"])
streams = Gauge("lab_streams", "Active SSE responses")
ready = Gauge("lab_ready", "Dependency readiness", ["service"])
depth = Gauge("lab_queue", "Pending default queue messages")
jobs = Gauge("lab_active", "Experiments currently queued or running", ["state"])
events = Gauge("lab_events", "Persisted lifecycle transitions", ["state"])
verdicts = Gauge("lab_cases", "Persisted case counts", ["verdict"])
duration = Gauge("lab_duration_seconds", "Average seconds from running to terminal")
failures = Gauge("lab_worker_failures", "Failed experiments that started execution")
states = ("created", "queued", "running", "failed", "cancelled", "completed")
outcomes = ("violation", "prevented", "success", "failed", "false_positive", "inconclusive")


def log(service: str, event: str, severity: str = "INFO", **fields: object) -> None:
    print(json.dumps(dict(timestamp=datetime.now(UTC).isoformat(), service=service,
                          event=event, severity=severity, **fields)), flush=True)


class Observe:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        started = perf_counter()
        rid = uuid4().hex
        status = 500
        streaming = False

        async def respond(message: Message) -> None:
            nonlocal status, streaming
            if message["type"] == "http.response.start":
                status = message["status"]
                headers = message.setdefault("headers", [])
                headers.append((b"x-request-id", rid.encode()))
                if any(k == b"content-type" and v.startswith(b"text/event-stream") for k, v in headers):
                    streaming = True
                    streams.inc()
            await send(message)

        try:
            await self.app(scope, receive, respond)
        finally:
            if streaming:
                streams.dec()
            route = getattr(scope.get("route"), "path", "unknown")
            requests.labels(route, str(status)).inc()
            latency.labels(route).observe(perf_counter() - started)
            if route not in ("/metrics", "/api/v1/ready") or status >= 400:
                log("api", "response", "WARNING" if status >= 400 else "INFO",
                    request_id=rid, route=route, status=status)


def metrics(request: Request) -> Response:
    token = os.getenv("METRICS_TOKEN")
    if not token or not secrets.compare_digest(request.headers.get("authorization", "").encode(),
                                                ("Bearer " + token).encode()):
        raise HTTPException(404)
    try:
        with engine.connect() as conn:
            active = dict(conn.execute(text(
                "SELECT status,count(*) FROM experiments WHERE status IN ('queued','running') GROUP BY status")).all())
            for state in ("queued", "running"):
                jobs.labels(state).set(active.get(state, 0))
            counts = dict(conn.execute(text(
                "SELECT status,count(*) FROM events WHERE scenario IS NULL GROUP BY status")).all())
            results = dict(conn.execute(text(
                "SELECT verdict,count(*) FROM events WHERE scenario IS NOT NULL GROUP BY verdict")).all())
            seconds, failed = conn.execute(text("""
                SELECT avg(extract(epoch FROM finish.created_at - start.created_at)),
                       count(*) FILTER (WHERE finish.status = 'failed')
                FROM events start JOIN events finish USING (experiment_id)
                WHERE start.status = 'running' AND start.scenario IS NULL
                  AND finish.status IN ('completed','cancelled','failed')
            """)).one()
            for state in states:
                events.labels(state).set(counts.get(state, 0))
            for outcome in outcomes:
                verdicts.labels(outcome).set(results.get(outcome, 0))
            duration.set(float(seconds) if seconds is not None else float("nan"))
            failures.set(failed)
        ready.labels("postgres").set(1)
    except Exception:
        ready.labels("postgres").set(0)
    try:
        with Redis.from_url(app.conf.broker_url, socket_connect_timeout=1, socket_timeout=1) as broker:
            depth.set(broker.llen(app.conf.task_default_queue))
            ready.labels("worker").set(broker.exists("lab:heartbeat"))
        ready.labels("redis").set(1)
    except Exception:
        ready.labels("redis").set(0)
        ready.labels("worker").set(0)
        depth.set(float("nan"))
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
