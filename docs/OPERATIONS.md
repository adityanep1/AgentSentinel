# Local operations

Use a clean checkout, Docker Compose v2+, Node 22.18 and Python 3.12. Use synthetic data only. Run from the repository root. Store .env.backend privately alongside its matching volumes. The bootstrap appends only missing random secrets. Never print expanded Compose settings, browser storage or raw container environments.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-backend.txt -r requirements-telemetry.txt
.\.venv\Scripts\python.exe -m backend.app.config
docker compose --env-file .env.backend --profile app up -d --build --wait
docker compose --env-file .env.backend --profile app ps
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
```

Use http://127.0.0.1:58080 for the built frontend. API and database development ports stay loopback-only. See [backend](BACKEND.md) and [frontend](../frontend/README.md) for host development. Use a separate PowerShell window and dot-source `. .\infrastructure\lab.ps1` before `docker compose up -d --build --wait` to use the disposable sentinel6 acceptance project instead. It uses independent volumes and ports 59080, 59000, 55438 and 56380. Do not point disruptive tests at the normal lab.

## Configuration

- Set ALLOW_REGISTRATION=0 after provisioning. Existing users can log in. Default 1 supports local tests.
- AUTH_PER_MINUTE defaults to 60 authentication attempts per direct peer. Nginx shares one bucket across proxied clients. RUN_PER_MINUTE defaults to 20 each for creation and submission per owner. Fixed windows live in one API process and reset at restart. MAX_ACTIVE defaults to three queued or running jobs per user. Database user locks serialize admissions.
- The worker checks stale claims every ten seconds. STALE_SECONDS defaults to 300. The acceptance override uses 20. A stopped worker must return before recovery runs.
- API and proxy cap POST bodies at 16 KiB. Forwarded identity headers are ignored. No cross-origin access is enabled. The proxy disables streaming buffers. HTTP is for loopback only.
- Recreate affected containers after changing environment variables. Rotate database passwords through the database administrator before updating the file. Coordinate Redis credential changes with the broker, API and workers. Treat Docker access as privileged. The containers limit resources and capabilities but do not sandbox arbitrary hostile code.

## Backup and rollback

For a repeatable lab restore check, leave sentinel6 idle and run `.\.venv\Scripts\python.exe -m infrastructure.restore_check` from the repository root. The drill reads only the sentinel6 PostgreSQL container. It keeps the custom-format archive in memory and restores it in one transaction into a uniquely named, network-disabled container with tmpfs storage. Only the temporary container is stopped on exit. A concurrent write can cause a mismatch, so rerun against an idle lab if necessary.

The latest release drill restored 228,558 archive bytes. Row counts and sorted SHA-256 fingerprints of every complete row matched across one Alembic revision, 50 users, 46 token records, 72 experiments, 1,323 cases and 1,595 events. This verifies logical data restoration at lab scale. It does not establish recovery time, off-host durability or a production cutover procedure.

## Public deployment prerequisites

Keep this deployment on loopback. Before exposing any service, terminate HTTPS with managed certificate renewal, redirect HTTP, enable HSTS after validating TLS and define a trusted proxy boundary. Block direct external access to the API, PostgreSQL, Redis, Grafana and Prometheus. Replace local environment files with managed, access-controlled and rotated secrets. Disable open registration and provision accounts through a controlled process. Use separate least-privilege application and migration roles. Protect backup archives, restrict retention and test restores from independent storage.

The current API counts the direct peer, so proxied users share an authentication bucket. Counters reset on restart and scale independently per process. Establish shared atomic limits before adding replicas. Existing database admission locks protect each owner but do not bound aggregate demand across owners. Validate the two-CPU, 512 MiB API and single-worker limits with an agreed workload, monitor queue age and saturation, and set retention, alerting and recovery objectives. Keep the full monitoring gate in force.

## Manual archive and rollback

Stop submissions, drain active work and back up the database before changing releases. Use restricted encrypted storage outside the checkout. Dumps include hashes and private operational records. Never attach them to reports. In a shell targeting the intended Compose project, with COMPOSE_ENV_FILES=.env.backend and COMPOSE_PROFILES=app, use these commands. Choose a fresh backup filename and a new unused restore database. Validate the archive and check row counts, migration version and ownership before switching any clients.

```powershell
docker compose exec -T postgres pg_dump -U sentinel -Fc -f /tmp/lab.dump sentinel
docker compose cp postgres:/tmp/lab.dump E:/restricted/lab.dump
docker compose cp E:/restricted/lab.dump postgres:/tmp/verify.dump
docker compose exec -T postgres pg_restore -l /tmp/verify.dump
docker compose exec -T postgres createdb -U sentinel lab_verify
docker compose exec -T postgres pg_restore -U sentinel -d lab_verify --exit-on-error --no-owner /tmp/verify.dump
docker compose exec -T postgres psql -U sentinel -d lab_verify -c "SELECT version_num FROM alembic_version"
```

Alembic upgrades before API startup. For rollback stop the new app services, use the previous reviewed checkout and rebuild against a compatible schema. Restore into an isolated database for incompatible changes. Never downgrade or overwrite a populated lab automatically. Keep Redis queue data separate from restored experiments. Reconcile unfinished jobs before resuming. Use compose stop to preserve volumes.

For 502 check API health and migrations. For 503 inspect database and broker health. For 429 wait for the window or completed jobs. If a stream stops, check token expiration and resume with the last sequence. Inspect only sanitized logs. A failed worker does not replay partial measurements. Create a new experiment after failure.

## Observed acceptance stack

Use a separate PowerShell session. The lab script sets project and port overrides. Run the bootstrap even if upgrading a Phase 5 checkout. Never commit .env.backend, .env.metrics or .env.scrape.

```powershell
. .\infrastructure\lab.ps1
$env:COMPOSE_FILE='docker-compose.yml;infrastructure/monitor.yml'
.\.venv\Scripts\python.exe -m backend.app.config
docker compose up -d --build --wait
docker compose ps
$env:DB_PORT='55438'
$env:REDIS_ADDRESS='127.0.0.1:56380'
$env:SENTINEL_INTEGRATION='1'
.\.venv\Scripts\python.exe -m pytest -q --tb=short
Set-Location frontend
npm.cmd ci
npm.cmd run lint
npm.cmd test
npm.cmd run build
.\node_modules\.bin\playwright.cmd install firefox chromium --only-shell
npm.cmd run e2e
node monitor.mjs
Set-Location ..
```

The lab UI is http://127.0.0.1:59080. Grafana at http://127.0.0.1:53000/d/sentinel/agentsentinel-lab uses admin and the generated GRAFANA_PASSWORD. Grafana persists its original credential in the dashboards volume. Prometheus has no host port. The metrics token is separate from user credentials. Keep both monitoring services local. Avoid running acceptance and normal stacks with the monitoring overlay simultaneously because Grafana uses the same port.

The single API process tracks HTTP counts by route template and status, response duration including streams and current streams. The scrape queries PostgreSQL for transitions, active jobs, completed case verdicts, worker-started failures and mean elapsed time from claim to terminal event. Redis provides queue length and a worker heartbeat. Check readiness before relying on stored counts. Process memory covers the API only. HTTP request IDs appear on responses and in application JSON logs. Worker records use experiment IDs. Framework startup messages have their own format.

## Fault drill and small performance runs

Use the acceptance shell above and no other active users. Only the sentinel6 worker is forcibly interrupted. A transaction holds the cases table during the drill and releases the lock on disconnect. Redis and PostgreSQL restart with the same volumes. Do not run this on a shared project. Run the performance tests separately after health recovers and image builds finish.

```powershell
.\.venv\Scripts\python.exe -m infrastructure.reliability
py -3.12 -m venv .venv-ops
.\.venv-ops\Scripts\python.exe -m pip install -r requirements-ops.txt
.\.venv-ops\Scripts\python.exe -m locust -f tests/performance/locustfile.py --headless -u 1 -r 1 -t 15s --only-summary
docker compose ps
docker stats --no-stream
```

Only if healthy, repeat with -u 3. In a second terminal run `.\.venv\Scripts\python.exe -m infrastructure.sample` for 60 samples. Percentiles are Locust bucket estimates. Sampled maxima can miss short spikes. Queue depth is Redis messages, not active workers. Database state and broker length can differ briefly. Keep reports private. Review [acceptance notes](PHASE6.md) before any release decision.
