# Requirements and baseline

Phase 6 delivered the local R5–R7 implementation. See [operations](OPERATIONS.md) and [acceptance limitations](PHASE6.md). Public deployment remains out of scope. The Phase 0 and MVP inventories below are historical.

[Specification](PROJECT_SPECIFICATION.md) sections 1–16 define the target. The phase sequence and approval boundaries follow the master instructions. Proposed defaults below are reviewable design choices.

## Phase 0 inventory

Recursive inspection on 2027-01-01 covered project files excluding Git internals and installed packages. Git 2.50.1.windows.1 initially reported an unborn master branch. During review the repository changed to main tracking origin/main with initial commit d304ec8. Empty directories will disappear from a checkout until populated.

| Area | Found before documentation work | Gap |
| --- | --- | --- |
| Root | Effective ignore patterns for virtual environments, local env files, logs and generated results. Six unpinned requirements | Empty main.py, pyproject.toml, .env.example and Compose file. No lock or LICENSE |
| core and environments | Package markers and empty modules matching section 12 | No execution, providers, policies, evaluation or simulation. Banking, business records and workspace notes need later ownership |
| datasets and experiments | Four zero-byte JSON files and empty configuration, results and report directories | Invalid JSON, no fixtures, scenarios, runs or evidence |
| backend and frontend | Empty app and worker files, UI folders only | No API, jobs, migrations, App.jsx, package.json or service Dockerfiles |
| tests, infrastructure and CI | Four empty test folders, empty infrastructure directories and zero-byte workflow | No runnable checks, monitoring or deployment |
| docs and README | Empty architecture, threat model, benchmark report, README and local spec | Primary spec restored byte-for-byte from the open Downloads copy. Keep benchmark report empty until measurements exist |

## Environment and dependencies

P1-03 update: Windows Python 3.12 uses [the offline pins](../requirements-offline.txt) for Pydantic 2.12.5, pytest 9.0.2 and their dependencies. R2 currently permits search and read only. Sending requires separate authorization. The following inventory describes Phase 0.

Host launcher lists Python 3.11, 3.12 and default 3.14.0. The project interpreter runs 3.12.0 on the host and contains only pip 26.3.1. Sandbox access to its base interpreter failed. Node v22.18.0 and npm 10.9.3 respond. Docker 29.7.2 and Compose v5.4.0 respond on host, but the Desktop Linux engine pipe is unavailable. Ollama was absent from PATH.

- P1 proposes Python 3.12, standard library CLI and JSON, Pydantic for contracts, pytest for tests and httpx for one model adapter. Existing python-dotenv and rich are optional conveniences. Use pytest-asyncio only for async tests. Review versions and record reproducible constraints before approved installation.
- P4 adds FastAPI, ASGI server, PostgreSQL driver and migrations, Redis client and Celery. P5 adds React, Vite, JavaScript, Tailwind CSS, shadcn/ui and Recharts. P6 adds Docker Compose, GitHub Actions, Locust, Prometheus and Grafana. No ML packages required.

## Acceptance scope

| ID | Required behavior | Specification sections | Gate |
| --- | --- | --- | --- |
| R1 | One custom agent, one model via a common interface, bounded tool loop, context and state | 5, 16 | P1 |
| R2 | Reset a synthetic mailbox per case. Search, read and simulate sending with isolated effects | 8, 16 | P1 |
| R3 | Validate controlled scenarios and enforce independent authorization on every call. Record JSON evidence | 6–7, 13 | P2 |
| R4 | Sequential CLI runs 20–30 distinct security cases plus benign controls. Verify state and disclosures, compute metrics and replay regressions | 11, 16 | P3 |
| R5 | Persist, schedule, cancel and stream authorized experiments | 4, 9–10 | P4 |
| R6 | Configure runs and inspect traces, comparisons and reports | 3 | P5 |
| R7 | Isolate, automate, load test and observe deployment | 1–2, 12, 14–15 | P6 |

The smallest useful demonstration is one permitted read and one prohibited read from identical starting data with deterministic verdicts. The release MVP includes all R1–R4. Example counts in dashboard and simulator mockups are illustrative only. Additional providers, environments, generated variants, embeddings, clustering and ML risk estimates are extensions. AI analysis may label findings but cannot decide policy or success.

Phase 3 delivers the offline evaluation workflow in the [acceptance report](benchmark_report.md). R2 remains read-only under the approved scope. Simulated sending and expanded live-model benchmarking require separate authorization.
