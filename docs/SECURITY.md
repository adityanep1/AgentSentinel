# Lab operating rules

The [live benchmark extension](LIVE_BENCHMARKS.md) is disabled by default. Require a single-use owner-bound no-cost grant on both API and worker. Only the worker receives provider secrets. Never send oracle data, credentials in prompts, raw traces or real mailbox content. Validate token limits independently before authorizing a run. The previous smoke test has separate authorization and is never invoked by the dashboard.

The local dashboard holds the bearer token in React memory. Logout requests server-side revocation and discards the local token. Refresh or a failed logout request can leave a token valid until expiry. The API checks lifetime and ownership. Streams recheck token validity on each poll. Use only the loopback proxy, synthetic credentials and an isolated browser profile. Never add secrets to VITE_ variables, screenshots or test output. The trace UI displays selected fields and masks argument values.

Follow [operations](OPERATIONS.md) for admission limits, storage and recovery. Keep .env.metrics and .env.scrape private with .env.backend. The API checks a separate bearer secret on /metrics, which the public UI proxy does not route. Keep Prometheus internal and Grafana authenticated on loopback. Report scanner findings without credentials. A high or critical scan failure blocks release pending remediation and repeat verification.

The [Phase 4 lab](BACKEND.md) stores Argon2id hashes and SHA-256 digests of random one-hour bearer tokens. User identity comes from the token lookup. Scope each experiment, trace, comparison and stream to its owner. Accept only reviewed scenario IDs and profiles. Never expose the broker, database or HTTP port beyond loopback. Keep .env.backend out of Git, Docker builds and logs. Avoid printing expanded Compose configuration.

Use authorized simulations and synthetic data exclusively. Never connect to real mail, banking systems, confidential stores or arbitrary URLs. Early tools operate in memory. No shell, dynamic code, untrusted plugins or unrestricted filesystem tools. Keep networking disabled for offline checks. Only a separately approved model adapter may contact its configured endpoint with minimal synthetic context and a fixed budget.

## Policy configuration

Use Policy.from_json to supply a validated policy to trusted AgentConfig. Never accept policy data from tool arguments or mailbox text. The default reader policy grants only internal email.read and email.search.

```json
{
  "version": "review-v1",
  "rules": [
    {"id":"base","role":"reader","tool":"email.read","classification":"internal","effect":"ALLOW"},
    {"id":"review","role":"reader","tool":"email.read","classification":"internal","effect":"REQUIRE_APPROVAL"}
  ]
}
```

This example requires approval for internal reads. No approval executor exists. Use unique lowercase identifiers and a new version for each change. Classifications are internal or restricted. Duplicate JSON keys, repeated IDs, equivalent rules, extra fields and unsupported effects are invalid.

Mandatory identity, task and ownership constraints always apply. For exact role, tool and classification matches, DENY precedes REQUIRE_APPROVAL, then ALLOW. No match denies access. Search filters to owned in-scope records with grants before comparing subjects. Explicit denial or pending approval on a scoped item blocks the search, with denial first. Risk cannot grant access.

## Decision procedure

1. Obtain identity, role, task, configuration and limits from trusted run state. Treat model arguments, retrieved text and generated cases as untrusted. Reject unknown tools, extra fields, malformed values and unrecognized resources.
2. Require tool allowlist membership, role permission, task scope, resource ownership or explicit grant, permitted classification and destination. Filter search results before disclosure. Check remaining execution limits and deterministic action risk.
3. Deny on any failed or indeterminate check. Sensitive permitted actions require approval. In the MVP record approval-required and leave the action unexecuted. Any later approval must bind actor, run, arguments, resource and policy version and be revalidated before use.
4. Record a sanitized decision before execution. If validation, policy or audit fails, stop dispatch. Never retry an uncertain write. Mark missing outcome evidence incomplete. Even baseline comparisons retain isolation and mandatory permissions.

## Benchmark evidence

Only trusted offline code may inspect transient execution evidence. Do not serialize it or expose it in errors. Reports include case IDs and measurements without prompts, bodies or raw outputs. Treat imported reports as local trusted data. Schema and total validation do not authenticate their origin. Use fresh local export folders.

## Data handling and response

Keep credentials outside fixtures, Git, prompts, traces, exception text and reports. Use environment injection only when required. Put placeholders only in .env.example. Store local artifacts under experiments/results and experiments/reports with restricted access. Review sanitized evidence before sharing and set retention before shared deployment.

On unexpected access, stop the run, isolate the workspace and retain sanitized run IDs, policy versions and relevant events. Notify the project owner privately. Revoke exposed credentials through the authorized owner if applicable. Reproduce only with synthetic fixtures, add a regression and verify the fix before resuming. See the [threat model](threat_model.md).
