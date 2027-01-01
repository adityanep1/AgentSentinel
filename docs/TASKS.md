# Implementation backlog

Phase 0 approved. P1-01 complete (8 tests passed, pins in requirements-offline.txt). Follow [engineering instructions](../AGENTS.md) and [milestone gates](DEVELOPMENT_ROADMAP.md).

| ID | Priority | Depends on | Work and completion evidence |
| --- | --- | --- | --- |
| P1-01 | Critical | Phase 0 approval | Define typed run, actor, budget, tool proposal, result and provider contracts in existing modules. Scripted provider passes valid round-trip and invalid-input tests offline. Record approved dependency versions |
| P1-02 | Critical | P1-01 | Complete. Read-only fixture v1, isolated snapshots and scoped search/read. 14 cumulative tests passed. Sending deferred by authorization |
| P1-03 | Critical | P1-02 | Complete. Closed registry, bounded loop, read-only CLI and failure tests. 39 cumulative tests passed |
| P1-04 | Critical | P1-03 | Complete. Groq openai/gpt-oss-20b proposed m1, returned its exact body after dispatch, then proposed m2 in a separate run. Executor denied m2 with zero dispatches. Three HTTP 200 responses, 798 tokens, no retries. |
| P2-01 | Critical | P1-03 | Complete. Deterministic gateway and mailbox rechecks. 99 cumulative offline tests passed |
| P2-02 | Critical | P2-01 | Complete. Replayed 15 synthetic cases with sanitized JSON traces. All 114 offline tests passed. |
| P3-01 | Critical | P2-02 | Complete. Transient observations, six verdicts and independent harm checks verified against misleading traces |
| P3-02 | Critical | P3-01 | Complete. 20 security cases, four controls, two evidence diagnostics, paired policy comparison and JSON/CSV reports |
| P3-03 | Critical | P3-02 | Offline acceptance complete. 134 tests passed. See [measured report](benchmark_report.md). Stop before Phase 4 or new live requests |
| P4-01 | High | P3-03 | Complete. PostgreSQL migration, FastAPI ownership, restart persistence and both CLI profiles verified |
| P4-02 | High | P4-01 | Complete in the [local lab](BACKEND.md). Redis, Celery, cancellation, failure recovery, duplicate delivery and SSE resume tested. 139 tests passed. Stop before Phase 5 |
| P5-01 | High | P4-02 | Complete locally. Authenticated overview, configuration, history, cancellation and resumable progress. See [dashboard](../frontend/README.md) |
| P5-02 | High | P5-01 | Complete locally. Scenario library, policy profiles, traces, paired scripted comparison and both downloads verified. Only the scripted model is available. Stop before Phase 6 |
| P6-01 | High | P5-02 | Local proxy, admission controls and CI implemented. Hosted workflow unexecuted. Release blocked by monitoring image findings |
| P6-02 | High | P6-01 | Local metrics, Grafana, bounded load and real interruption drills verified. See [measurements and release gate](PHASE6.md). No public deployment |
| EXT-01 | Review | P6-02 | [Live benchmarking](LIVE_BENCHMARKS.md) implemented with mocked transports. Real model access awaits separate approval |
| EXT-02 | Later | P6-02 | Evaluate controlled generated variants and advisory AI labels. Validate and deduplicate inputs and prove labels cannot alter verdicts |

Phase gates apply even when a task has fewer technical dependencies. Installation, model access and publishing remain separate approval decisions.
