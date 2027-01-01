# Phase 4 local lab

Use synthetic usernames and passwords only. Run PowerShell from the repository root with Docker Desktop running Linux containers. The Python 3.12 virtual environment must already exist. The configuration command appends missing random passwords to ignored .env.backend. Keep it private and retain it with the volumes. Changing the file does not reset PostgreSQL credentials.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-backend.txt -r requirements-telemetry.txt
.\.venv\Scripts\python.exe -m backend.app.config
docker compose --env-file .env.backend --profile app up -d --build --wait
.\.venv\Scripts\python.exe -m backend.smoke
```

Open [Swagger](http://127.0.0.1:58000/docs) or /openapi.json. The API migrates PostgreSQL before serving. Stop without removing data using `docker compose --env-file .env.backend --profile app stop`.

## Host development and tests

Use this alternative for development. The isolated lab uses PostgreSQL on loopback port 55437 and Redis on 56379. Tests use a random queue, insert synthetic accounts and retain their runs. Run only against the lab because recovery scans all expired claims in its database.

```powershell
docker compose --env-file .env.backend up -d --wait postgres redis
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
$env:SENTINEL_INTEGRATION='1'
.\.venv\Scripts\python.exe -m pytest tests/integration/test_backend.py -q --tb=short
.\.venv\Scripts\python.exe -m pytest -q --tb=short
```

Run the following in separate terminals after testing.

```powershell
.\.venv\Scripts\python.exe -m celery -A backend.workers.celery_app:app worker --pool=solo --concurrency=1 --without-gossip --without-mingle
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --port 58000 --no-access-log
```

## REST contract

All paths below use /api/v1. Register and log in with a lowercase username starting with a letter (3–40 letters, digits or underscores) and a password (12–128 characters). Use the returned access_token in the Authorization Bearer header. Never put it in URLs. Other than auth and probes, all resources require authentication. A foreign resource returns 404.

| Method | Path | Purpose |
| --- | --- | --- |
| POST | /auth/register, /auth/login | Create account, obtain one-hour opaque token |
| POST | /auth/logout | Revoke the current session and close its active streams at the next database poll |
| GET | /health, /ready | Process, PostgreSQL and broker probes. Readiness does not verify worker availability |
| GET | /scenarios, /models, /policies | Reviewed identifiers, scripted provider and profiles |
| POST | /policies | Validate selection without changing shared rules |
| POST | /experiments | Create with {} for standard, or {"profile":"strict","scenarios":["allowed","foreign"]}. Default selection excludes two diagnostics |
| GET | /experiments, /experiments/{eid} | History and details |
| POST | /experiments/{eid}/run, /experiments/{eid}/cancel | Enqueue (202) or cancel |
| GET | /experiments/{eid}/results, /traces/{case_id} | Ordered cases and sanitized decisions |
| GET | /benchmarks?eid={eid} | Aggregate metrics |
| GET | /experiments/{eid}/export?format=json | Validated report or format=csv for case rows |
| GET | /experiments/{eid}/compare/{other} | Compare equal scenario sets |
| GET | /experiments/{eid}/stream | Authenticated SSE |

History and results accept limit 1–100 and offset 0–100000. Use a streaming fetch client with bearer headers. Each event has an integer id and lifecycle name. JSON contains sequence, status, done, total, scenario and verdict. Ignore heartbeat comments. Reconnect with Last-Event-ID set to the last processed sequence after disconnect or the 60-second stream limit. Stop at completed, failed or cancelled. Each subscription authenticates at open.

## Persistence and recovery

Revision e412db40b136 creates UUID records with UTC timestamps. Users own experiments and token digests. Experiments hold JSONB selection and validated final report including aggregate metrics. Cases store a unique experiment/scenario pair with typed results and sanitized trace. Events have unique per-experiment sequences. The report completeness flag describes evidence quality independently of job completion.

Created may queue or cancel. Queued may run, fail or cancel. Running may complete, fail or cancel. Terminal states cannot restart. PostgreSQL row locks serialize claims, case commits, cancellation and terminal events. A cancellation can let an in-flight synthetic case finish locally but prevents further persistence. Workers revalidate stored selections and invoke the CLI benchmark with a case observer. Per-case database commits contribute to throughput timing. Compare deterministic fields only.

Redis carries JSON tasks with an experiment UUID. Late acknowledgement and unique claims make duplicate deliveries harmless. Transient claim errors get at most two retries. Execution errors fail without replaying partial work. A worker timer checks every 30 seconds for queued or running jobs with no event for five minutes and fails them. Restart a stopped worker to resume sweeping. Publishing and SQL commit are separate operations. Check experiment status after a queue error. Partial rows remain inspectable and no aggregate is published on failure.

Keep the stack local. See [operations](OPERATIONS.md) for registration controls, admission limits and monitoring. No model credentials or live providers are needed.
