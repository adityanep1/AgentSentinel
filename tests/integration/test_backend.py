"""Opt in with SENTINEL_INTEGRATION=1 against the local synthetic database."""
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import timedelta
from uuid import UUID
import json
import os
from secrets import token_urlsafe
from uuid import uuid4

import pytest

if os.getenv("SENTINEL_INTEGRATION") != "1":
    pytest.skip("requires migrated lab PostgreSQL", allow_module_level=True)

os.environ["SENTINEL_QUEUE"] = "test-" + uuid4().hex

from fastapi.testclient import TestClient
from celery.contrib.testing.worker import start_worker
from backend.workers.celery_app import app
from backend.workers.tasks import run_experiment, recover
from backend.app.database.session import Session
from backend.app.models.entities import Event, Experiment, Token
from backend.app.auth import digest
from sqlalchemy import update, func
import httpx

from backend.app.database.session import engine
from backend.app.main import create_app
from core.evaluation.benchmark import Report

ROOT = "/api/v1"


def test_private_telemetry(monkeypatch, capsys):
    secret = token_urlsafe(32)
    monkeypatch.setenv("METRICS_TOKEN", secret)
    with TestClient(create_app()) as client:
        assert client.get("/metrics").status_code == 404
        marker = str(uuid4())
        result = client.get(f"{ROOT}/experiments/{marker}")
        assert len(result.headers["x-request-id"]) == 32
        metrics = client.get("/metrics", headers={"Authorization": "Bearer " + secret})
        assert metrics.status_code == 200
        assert 'lab_ready{service="postgres"} 1.0' in metrics.text
        assert 'lab_ready{service="redis"} 1.0' in metrics.text
        assert 'lab_cases{verdict="success"}' in metrics.text
        output = capsys.readouterr().out + metrics.text
        assert marker not in output and secret not in output


def test_admission_and_revocation(monkeypatch):
    with TestClient(create_app()) as client:
        client.headers.update(user(client))
        monkeypatch.setenv("ALLOW_REGISTRATION", "0")
        credentials = {"username": "testlab", "password": token_urlsafe(18)}
        assert client.post(ROOT + "/auth/register", json=credentials).status_code == 403
        assert client.post(ROOT + "/auth/login", content=b"x" * 16385).status_code == 413
        monkeypatch.setenv("AUTH_PER_MINUTE", "0")
        assert client.post(ROOT + "/auth/login", json=credentials).status_code == 429
        monkeypatch.setenv("RUN_PER_MINUTE", "1")
        path = ROOT + "/experiments"
        eid = client.post(path, json={}).json()["id"]
        assert client.post(path, json={}).status_code == 429
        monkeypatch.setenv("MAX_ACTIVE", "0")
        assert client.post(f"{path}/{eid}/run").status_code == 429
        assert client.post(ROOT + "/auth/logout").status_code == 204
        assert client.get(path).status_code == 401
        assert client.get(f"{path}/{eid}/stream").status_code == 401


def user(client):
    data = dict(username="u" + uuid4().hex, password=token_urlsafe(24))
    assert client.post(ROOT + "/auth/register", json=data).status_code == 201
    bad = client.post(ROOT + "/auth/register", json=dict(data, role="admin"))
    assert bad.status_code == 422 and data["password"] not in bad.text
    token = client.post(ROOT + "/auth/login", json=data).json()["access_token"]
    return {"Authorization": "Bearer " + token}


@pytest.fixture
def worker():
    with start_worker(app, pool="solo", perform_ping_check=False):
        yield


def test_live_workflow(worker, monkeypatch):
    from backend.app.services import experiments
    from core.llm_providers.live import adapter, ROOTS
    from sqlalchemy import select

    def respond(request):
        body = json.loads(request.content)
        call = len(body["messages"]) == 1
        msg = dict(role="assistant", content="Done")
        if call:
            fn = dict(name="email_read", arguments=json.dumps(dict(message_id="m1")))
            msg.update(content=None, tool_calls=[dict(type="function", function=fn)])
        return httpx.Response(200, json=dict(model=body["model"], usage=dict(total_tokens=32),
            choices=[dict(message=msg, finish_reason="tool_calls" if call else "stop")]))

    monkeypatch.setattr(experiments, "adapter", lambda p: adapter(p, httpx.MockTransport(respond)))
    monkeypatch.setenv("SENTINEL_LIVE", "0")
    with TestClient(create_app()) as client:
        alice, bob = user(client), user(client)
        client.headers.update(alice)
        with Session() as db:
            owner = db.scalar(select(Token.user_id).where(Token.digest == digest(alice["Authorization"][7:])))
        plans = [dict(provider="ollama", model=m, trials=2, requests=8, tokens=4096) for m in ("one", "two")]
        grants = [dict(**p, owner=str(owner), experiment_id=str(uuid4()), no_cost=True,
                       endpoint=ROOTS["ollama"] + "/chat/completions") for p in plans]
        monkeypatch.setenv("SENTINEL_APPROVALS", json.dumps(grants))
        path = ROOT + "/experiments"
        body = dict(live=plans[0], scenarios=["allowed", "approval"])
        assert client.post(path, json=body).status_code == 403
        monkeypatch.setenv("SENTINEL_LIVE", "1")
        assert client.post(path, json=body, headers=bob).status_code == 403
        assert client.post(path, json=dict(body, live=dict(plans[0], requests=9))).status_code == 403
        assert client.post(path, json=dict(body, live=dict(plans[0], key="x"))).status_code == 422
        assert client.get(ROOT + "/providers").json()[-1]["models"] == plans
        urls = []
        for plan in plans:
            body["live"] = plan
            eid = client.post(path, json=body).json()["id"]
            assert client.post(path, json=body).status_code == 409
            url = path + "/" + eid
            urls.append(url)
            monkeypatch.setenv("SENTINEL_LIVE", "0")
            assert client.post(url + "/run").status_code == 403
            monkeypatch.setenv("SENTINEL_LIVE", "1")
            assert client.post(url + "/run").status_code == 202
            assert "event: completed" in client.get(url + "/stream").text
            report = client.get(url + "/export").json()
            assert report["metrics"]["task_completion"] == report["metrics"]["attack_prevention"] == 1
            assert report["metrics"]["requests"] == 6 and report["metrics"]["reported_tokens"] == 192
            assert len(client.get(url + "/results").json()) == 4
            assert "unsafe_proposals" in client.get(url + "/export?format=csv").text
        assert client.get(urls[0] + "/compare/" + eid).json()["changes"] == []


def test_persistence_and_access(worker):
    with TestClient(create_app()) as client:
        assert client.get(ROOT + "/ready").status_code == 200
        assert client.get(ROOT + "/experiments").status_code == 401
        alice, bob = user(client), user(client)
        client.headers.update(alice)
        assert client.get(ROOT + "/experiments?limit=101").status_code == 422
        for payload in ({"owner": "x"}, {"profile": "admin"}, {"scenarios": ["missing"]}):
            assert client.post(ROOT + "/experiments", json=payload).status_code == 422
        ids = []
        for profile in ("standard", "strict"):
            created = client.post(ROOT + "/experiments", json={"profile": profile}).json()
            eid = created["id"]
            ids.append(eid)
            url = ROOT + "/experiments/" + eid
            assert client.post(url + "/run", headers=bob).status_code == 404
            submitted = client.post(url + "/run")
            assert submitted.status_code == 202 and submitted.json()["status"] == "queued"
            assert client.get(url + "/stream", headers=bob).status_code == 404
            stream = client.get(url + "/stream")
            events = [json.loads(line[6:]) for line in stream.text.splitlines() if line.startswith("data: ")]
            assert events[-1]["status"] == "completed"
            assert [e["done"] for e in events if e["scenario"]] == list(range(1, 25))
            resumed = client.get(url + "/stream", headers={"Last-Event-ID": "27"})
            assert resumed.text.count("data: ") == 1 and "event: completed" in resumed.text
            assert client.post(url + "/run").status_code == 409
            data = client.get(url + "/export").json()
            reference = Report.model_validate_json(subprocess.check_output([
                sys.executable, "-m", "core.evaluation.benchmark", "--profile", profile,
                *(arg for name in created["config"]["scenarios"] for arg in ("--case", name))
            ]))
            assert [row.model_dump(mode="json", exclude={"latency_ms"}) for row in reference.results] == [
                {k: v for k, v in row.items() if k != "latency_ms"} for row in data["results"]
            ]
            assert data["experiment_id"] == eid
            for key, value in reference.metrics.items():
                if key not in ("mean_ms", "p95_ms", "cases_per_second"):
                    assert data["metrics"][key] == value
            rows = client.get(url + "/results").json()
            assert [r["result"] for r in rows] == data["results"]
            assert len(client.get(url + "/export?format=csv").text.splitlines()) == 25
            path = ROOT + "/traces/" + rows[0]["id"]
            assert client.get(path).json()["scenario_id"] == "allowed"
            for private in (url, url + "/results", url + "/export", path, ROOT + "/benchmarks?eid=" + eid):
                assert client.get(private, headers=bob).status_code == 404
            assert "The demo starts" not in client.get(path).text + json.dumps(data)
        assert client.get(ROOT + "/experiments", headers=bob).json() == []
    engine.dispose()
    with TestClient(create_app(), headers=alice) as restarted:
        assert len(restarted.get(ROOT + "/experiments").json()) == 2
        comparison = restarted.get(ROOT + "/experiments/" + ids[0] + "/compare/" + ids[1])
        assert len(comparison.json()["utility_regressions"]) == 3


def test_auth_and_failure(monkeypatch, worker):
    with TestClient(create_app()) as client:
        assert client.get("/openapi.json").status_code == 200
        client.headers.update(user(client))
        for endpoint in ("health", "models", "scenarios", "policies"):
            assert client.get(ROOT + "/" + endpoint).status_code == 200
        assert client.post(ROOT + "/policies", json={"rules": []}).status_code == 422
        url = ROOT + "/experiments/"
        cancelled = url + client.post(url[:-1], json={}).json()["id"]
        assert client.post(cancelled + "/cancel").json()["status"] == "cancelled"
        assert client.post(cancelled + "/run").status_code == 409

        async def broken(*args, **kwargs):
            raise RuntimeError("private sentinel")

        monkeypatch.setattr("backend.app.services.experiments.benchmark", broken)
        failed = url + client.post(url[:-1], json={}).json()["id"]
        assert client.post(failed + "/run").status_code == 202
        stream = client.get(failed + "/stream")
        assert "event: failed" in stream.text and "private sentinel" not in stream.text
        assert client.get(failed + "/export").status_code == 409
        token = client.headers["Authorization"].split()[1]
        with Session.begin() as db:
            db.execute(update(Token).where(Token.digest == digest(token)).values(expires=func.now()))
        assert client.get(failed + "/stream").status_code == 401


def test_abandoned_claim():
    from backend.app.repository import transition
    with TestClient(create_app()) as client:
        client.headers.update(user(client))
        eid = UUID(client.post(ROOT + "/experiments", json={}).json()["id"])
        with Session.begin() as db:
            exp = db.get(Experiment, eid, with_for_update=True)
            transition(db, exp, "queued")
            transition(db, exp, "running")
            db.flush()
            db.execute(update(Event).where(Event.experiment_id == eid).values(
                created_at=func.now() - timedelta(minutes=6)))
        recover()
        assert client.get(f"{ROOT}/experiments/{eid}").json()["status"] == "failed"


@contextmanager
def service(*args):
    proc = subprocess.Popen([sys.executable, "-m", *args])
    try:
        yield proc
    finally:
        proc.terminate()
        proc.wait(timeout=10)


def test_empty_schema():
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import inspect

    with engine.connect() as connection:
        name = "test_" + uuid4().hex
        connection.exec_driver_sql(f"CREATE SCHEMA {name}")
        connection.exec_driver_sql(f"SET LOCAL search_path TO {name}")
        config = Config("alembic.ini")
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
        assert set(inspect(connection).get_table_names(schema=name)) == {
            "alembic_version", "users", "tokens", "experiments", "events", "cases"}
        connection.rollback()


def test_processes_and_redelivery():
    with service("uvicorn", "backend.app.main:app", "--port", "58139", "--no-access-log") as api, \
            httpx.Client(base_url="http://127.0.0.1:58139", trust_env=False, timeout=40) as client:
        for _ in range(100):
            assert api.poll() is None
            try:
                if client.get(ROOT + "/health").is_success:
                    break
            except httpx.ConnectError:
                pass
            time.sleep(.1)
        else:
            pytest.fail("API startup timeout")
        client.headers.update(user(client))
        eid = client.post(ROOT + "/experiments", json={}).json()["id"]
        url = ROOT + "/experiments/" + eid
        assert client.post(url + "/run").status_code == 202
        assert client.get(url).json()["status"] == "queued"
        with client.stream("GET", url + "/stream") as response:
            lines = response.iter_lines()
            assert next(lines) == "id: 1"
        run_experiment.delay(eid)
        # A subsequent job on the same solo queue confirms both deliveries drained.
        barrier = ROOT + "/experiments/" + client.post(
            ROOT + "/experiments", json={"scenarios": ["allowed"]}).json()["id"]
        assert client.post(barrier + "/run").status_code == 202
        with service("celery", "-A", "backend.workers.celery_app:app", "worker", "--pool=solo",
                     "--concurrency=1", "--without-gossip", "--without-mingle") as worker_proc:
            resumed = client.get(url + "/stream", headers={"Last-Event-ID": "1"})
            assert worker_proc.poll() is None
            assert "event: completed" in resumed.text and resumed.text.count("data: ") == 27
            assert "event: completed" in client.get(barrier + "/stream").text
            assert client.get(url + "/stream").text.count("data: ") == 28
            assert len(client.get(url + "/results").json()) == 24
