# Architecture

The [live benchmark extension](LIVE_BENCHMARKS.md) adds optional server-approved plans to the existing experiment lifecycle. The worker wraps the compatible chat adapter in a shared usage meter and uses the existing runtime, gateway and evaluator for each isolated trial. The API reads sanitized JSONB checkpoints and completed reports. Scripted execution remains the default.

## Phase 6 local operations

Nginx serves the built dashboard and forwards /api/ without buffering. PostgreSQL stores claims and evaluator summaries. The solo worker pulses Redis and checks stale claims every ten seconds. Authentication and submission limits are per API process. A database lock serializes active-job checks for each owner. The optional monitoring overlay scrapes the API internally and provisions Grafana. Telemetry uses route templates, fixed state names and aggregate counts. See [operations](OPERATIONS.md).

## Phase 5 dashboard

React Router maps workspace pages. A session-scoped TanStack Query client owns server state. The Fetch adapter uses a same-origin Vite proxy and streams persisted SSE events. A new session receives an empty cache. Selection is validated through POST /policies before creation and submission. The dashboard reads aggregate metrics and comparisons from the service. Only presentation labels, status counts and formatting are local. See [dashboard contracts](../frontend/README.md).

## Phase 3 evidence and benchmark

The sequential runner validates both catalog files against reviewed scripts, constructs a fresh workspace and passes only task and tools to the scripted runtime along with normal run history. A private oracle defines the permitted action prefix, exact results, resource visibility, terminal status and budgets. The provider cannot receive the oracle through Request.

The optional Evidence collector snapshots the actual runtime mailbox before and after execution, copies proposals, records dispatch callbacks, cumulative dispatch counts, budgets, tool returns and final output. It stays in memory. The evaluator checks positive harm before checking trace completeness. Decisions alone cannot establish prevention. Public TraceRecorder data is used for consistency checks. Reports export only closed result fields. Compare by scenario ID, ignoring UUID and timing variation.

The benchmark is deliberately bound to one synthetic token per scripted response. Do not apply its consistency checks to live providers. Bump catalog and fixture versions when changing expectations or data. Comparisons assume trusted local artifacts.

## Phase 2 execution path

The runtime checks budgets and repeated proposals. The executor snapshots arguments. SecurityRequest binds trusted configuration and mailbox state to the untrusted proposal. The gateway validates the registered schema, ownership, task and policy. Decision carries effect, reason, matched IDs and risk. Only an audited ALLOW reaches runtime dispatch. Mailbox methods independently recheck permission.

Risk factors are scoped_read (10), restricted_data (50), approval (70) and mandatory_block (100). These ordinal scores describe decisions without affecting authorization.

The catalog contains versioned IDs and scripted proposals. Trusted setup selects fixed configurations and fresh snapshots. TraceRecorder captures run UUID, scenario, actor, policy version, step, normalized tool, redacted arguments, decision, reason, matched rules, risk, execution status, origins, elapsed milliseconds and cumulative usage. Unknown tools become unregistered. Model text, queries and bodies stay out of traces. Provider failures before a validated proposal have terminal status only. Missing audit evidence leaves the run incomplete. Pass a fresh recorder via trace= to retain its document. The scenario CLI exports JSON Lines to stdout. Durable storage and independent evaluation remain future work.

## P1-04 provider boundary

The standalone live_smoke.py probe restricts the destination and model, counts before HTTP dispatch, disables retries and caps each completion at 192 tokens. Each case uses at most two steps. Subsequent calls require matching Groq free-plan quota headers (100 requests per day and 8,000 tokens per minute at acceptance). A changed quota stops the probe for review. The probe compares model-proposed IDs, dispatch counts, exact allowed output and denial status without printing raw content. The live run reconciled 262 + 269 tokens for m1 and 267 for m2.

Settings read only the project-root .env via python-dotenv 1.2.1 without interpolation. Process variables take precedence per field. No credentials are exported to the process environment. Live acceptance requires an explicitly configured free-tier model with function calling and at most six HTTP requests including retries.

The CLI defaults to scripted execution. Explicit OpenAI selection loads process settings and uses one non-streaming HTTPS Chat Completions request per attempt. Redirects and environment proxies are disabled. HTTPX transport injection keeps tests offline. The adapter maps email_read and email_search to internal names from the run allowlist and reconstructs paired assistant/tool turns using local IDs. Actor, resource grants and budgets stay in trusted runtime state.

Accept one final text or one function proposal per turn. Reject duplicate JSON keys, ambiguous calls and invalid arguments. The executor rechecks schema and resource access. Count total_tokens or the sum of prompt and completion usage. Missing or inconsistent usage stops dispatch. The output cap cannot guarantee a hard billing ceiling because prompt usage is reported after the request.

The runtime owns the only retry counter. Connection failures and HTTP 429, 502, 503 and 504 may retry within step and time limits. Numeric Retry-After seconds are honored. Unsupported delay formats fail closed. Timeouts are terminal. Errors omit response bodies and credentials.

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

## Phase 4 service boundary

FastAPI validates identity, ownership and selection. PostgreSQL owns lifecycle, events and sanitized reports. Redis transports UUIDs to a Celery worker that locks each claim and checks cancellation at case boundaries. SSE reads committed events by sequence. See the [service contract](BACKEND.md). Evidence and snapshots stay in memory.

React reads REST resources and SSE through frontend/src/services. Hooks manage subscriptions, pages compose charts and components. Dashboard actions use the same authorization checks as other clients. Infrastructure owns container networks, CI, metrics and dashboards. See [roadmap](DEVELOPMENT_ROADMAP.md) for release gates.
