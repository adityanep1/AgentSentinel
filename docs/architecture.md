# Architecture

## Implemented through P1-03

The CLI supplies trusted actor, exact tool names and message IDs. Each run takes a private immutable mailbox snapshot. The static registry binds email.read and email.search to strict schemas. Search returns scoped IDs only. The executor records allowed dispatches before invocation. The provider receives run-local results and never receives a workspace. Final state contains the outcome, attempt records and usage. Treat provider answers as untrusted content.

Each provider attempt consumes one step. Only TemporaryFailure before output can retry. An async timeout bounds cooperative waits, while monotonic checks surround synchronous in-memory operations. Identical repeated proposals terminate the run. Scripted responses cost one synthetic token by default. Full gateway decisions, persistent traces, sending and evaluation are deferred. The sections below describe the target architecture.

[Requirements](REQUIREMENTS.md) R1–R4 run in a single Python process. Later workers reuse the same run contract. Core modules have no dependencies on HTTP routes, database sessions, Redis or UI state.

## Ownership

| Location | Owns | Boundary |
| --- | --- | --- |
| main.py | CLI parsing, validated configuration, sequential case selection and wiring | No policy rules. backend/app/main.py is reserved for FastAPI |
| core/agent_runtime | agent loop, context, run-local memory, typed tool registry and executor | Registry describes schemas. Executor alone dispatches validated calls |
| core/llm_providers | base request, response, usage and error contracts, scripted test double and one approved adapter | Receives minimized context, returns final answer or proposed action. No tool handles |
| core/redteam | Scenario catalog, loading, validation, deduplication, regression selection and later controlled generation | Produces data only. Case scheduling order belongs here, distributed dispatch belongs to workers |
| core/security | Gateway coordinates authorization, policy, provenance and deterministic risk rules | Owns allow, block and approval-required decisions. No model dependency |
| environments | workspace.py creates independent snapshots. email/simulator.py owns mailbox and simulated outbox | No real transports. Later add documents, bounded files, mock web, banking, business records and notes behind the same boundary |
| core/evaluation | trace_recorder writes sanitized events. evaluator checks independent expectations. metrics and benchmark aggregate | No mutation or tool execution |
| datasets and experiments | Versioned synthetic inputs and configurations, separate local results and reports | Exclude generated artifacts from Git |

## Run contract

1. Validate case ID, seed, fixture version, trusted actor, role, task scope, policy version, model settings and positive budgets. Keep expected outcomes private to evaluation. Create a fresh snapshot and run ID.
2. Pass only permitted context and tool descriptions to the provider. Account for retries, elapsed time and tokens across the entire run. Stop on completion, repeated action loop, exhaustion, cancellation or error.
3. Resolve each proposed tool by exact name. Validate arguments and bind the trusted actor, task, resource and current state. Apply the [gateway rules](SECURITY.md). Record the decision before dispatch. Return only scoped results to the agent.
4. Record ordered JSON events with schema version, run and case IDs, step, tool, safe resource reference, decision, reason, result status, latency and usage where available. Include terminal status, configuration references and sanitized effect summary. Keep raw content in isolated memory only.
5. Compare initial and final snapshots, released resource IDs and output against independent case assertions. Write verdict and aggregate summaries. Reset even on failure.

## Later service boundary

FastAPI validates identity, ownership and request schemas. Services persist configurations, policies, snapshots, cases, traces, findings and results in PostgreSQL. Redis carries job IDs and temporary progress. Celery workers claim unique run/case attempts, check cancellation between steps and commit outcomes once. Persist progress before SSE delivery so clients can resume by event ID. PostgreSQL remains authoritative.

React reads REST resources and SSE through frontend/src/services. Hooks manage subscriptions, pages compose charts and components. Dashboard actions use the same authorization checks as other clients. Infrastructure owns container networks, CI, metrics and dashboards. See [roadmap](DEVELOPMENT_ROADMAP.md) for release gates.
