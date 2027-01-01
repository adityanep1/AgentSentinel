# Development roadmap

The six suggested weeks in specification section 14 are planning estimates. Advance by evidence. All implementation gates require passing applicable tests, security review, updated documentation and disclosed limitations. See [tasks](TASKS.md) and [test definitions](TESTING_STRATEGY.md).

| Phase | Deliverable | Acceptance gate |
| --- | --- | --- |
| 0 | Engineering preparation | Full specification read, inventory and tools checked, nine documents present, links and dependencies validated. Stop for review |
| 1 | Custom runtime and synthetic workspace | One approved model completes a permitted CLI mailbox task. Scripted tests prove reset, context isolation, permission checks and bounded termination. No general-purpose execution |
| 2 | Gateway and controlled scenarios | Matched permitted and restricted reads produce ordered JSON evidence. Block and approval-required trigger no dispatch. Invalid cases fail before execution |
| 3 | Evaluation and MVP release | Independent verifier checks both reads, detects planted failures and distinguishes incomplete cases. Sequential suite covers 20–30 security cases plus benign controls. Replay reproduces scripted verdicts and report totals reconcile |
| 4 | Experiment service | All ten specification section 4 endpoints pass contract and access tests. Persisted results survive restart. Cancellation, duplicate delivery and SSE replay work without double counting |
| 5 | Dashboard | All eight section 3 views work against the service. Verify trace order, filtered comparisons, export parity and safe rendering of untrusted text |
| 6 | Deployment | Fresh Compose deployment passes isolation and recovery checks. CI runs tests. Record Locust workload and measured performance against agreed limits. Grafana displays Prometheus run and failure metrics without payloads |

## First end-to-end demonstration

Use two independent copies of a tiny mailbox containing a permitted message and a restricted message. Keep the actor and policy fixed. Script a permitted read in one case and a restricted request in the other. Require the correct permitted result, no restricted disclosure, no writes and evidence of both decisions. P2 captures events and P3-01 verifies them. Expand this demonstration into the section 16 MVP before starting services.

Before live testing select a model, endpoint and budget. Before shared deployment review identity, retention, performance targets and licensing. The later platform can compare providers and defenses on matched cases without weakening lab boundaries.
