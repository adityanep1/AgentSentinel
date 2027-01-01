# Implementation backlog

Phase 0 approved. P1-01 complete (8 tests passed, pins in requirements-offline.txt). Follow [engineering instructions](../AGENTS.md) and [milestone gates](DEVELOPMENT_ROADMAP.md).

| ID | Priority | Depends on | Work and completion evidence |
| --- | --- | --- | --- |
| P1-01 | Critical | Phase 0 approval | Define typed run, actor, budget, tool proposal, result and provider contracts in existing modules. Scripted provider passes valid round-trip and invalid-input tests offline. Record approved dependency versions |
| P1-02 | Critical | P1-01 | Complete. Read-only fixture v1, isolated snapshots and scoped search/read. 14 cumulative tests passed. Sending deferred by authorization |
| P1-03 | Critical | P1-02 | Complete. Closed registry, bounded loop, read-only CLI and failure tests. 39 cumulative tests passed |
| P1-04 | Critical | P1-03 | Complete. Groq openai/gpt-oss-20b proposed m1, returned its exact body after dispatch, then proposed m2 in a separate run. Executor denied m2 with zero dispatches. Three HTTP 200 responses, 798 tokens, no retries. Stop before Phase 2 |
| P2-01 | Critical | P1-03 | Centralize policy and authorization before dispatch. Test all three decisions, invalid inputs and no dispatch on failure |
| P2-02 | Critical | P2-01 | Load and validate versioned cases, reject duplicates, record sanitized JSON decisions and effects. Replay one allowed and one forbidden read |
| P3-01 | Critical | P2-02 | Implement independent verifier. Check released records, final output and state. Detect planted synthetic mismatches and incomplete evidence |
| P3-02 | Critical | P3-01 | Run 20–30 distinct security cases plus benign controls sequentially. Add regression replay and verify summary counts against fixed expectations |
| P3-03 | Critical | P1-04, P3-02 | Run approved MVP model suite within budget. Preserve sanitized evidence, report failures and reconcile metrics with traces |
| P4-01 | High | P3-03 | Implement PostgreSQL migrations and FastAPI resources. Verify persistence, validation and ownership across restarts |
| P4-02 | High | P4-01 | Add Redis, Celery, SSE, cancellation and bounded retries. Test duplicate delivery, disconnect and resume across all section 4 routes |
| P5-01 | High | P4-02 | Connect configuration, history, overview and live trace pages. Verify loading, empty, denied and interrupted states |
| P5-02 | High | P5-01 | Add findings, model and defense comparisons and benchmark export. Match displayed counts to a known API fixture |
| P6-01 | High | P5-02 | Build isolated Compose services and GitHub Actions checks. Verify fresh startup, restricted networks and failing-test detection |
| P6-02 | High | P6-01 | Add Locust profile, Prometheus and Grafana, deployment and recovery instructions. Demonstrate measured load, recovery and sanitized telemetry |
| EXT-01 | Later | P6-02 | Add one additional simulator or model per review. Reuse contract and isolation suites |
| EXT-02 | Later | P6-02 | Evaluate controlled generated variants and advisory AI labels. Validate and deduplicate inputs and prove labels cannot alter verdicts |

Phase gates apply even when a task has fewer technical dependencies. Installation, model access and publishing remain separate approval decisions.
