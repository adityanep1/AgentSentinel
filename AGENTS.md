# Engineering instructions

Read [the specification](docs/PROJECT_SPECIFICATION.md) in full, then [requirements](docs/REQUIREMENTS.md), [architecture](docs/architecture.md), [security](docs/SECURITY.md) and the selected [task](docs/TASKS.md). See [Phase 6 operations](docs/OPERATIONS.md) and [open release findings](docs/PHASE6.md). Keep disruptive checks in the dedicated acceptance project. Wait for separate approval before extensions, deployment or additional live runs.

Keep oracle expectations outside provider requests. Never export Evidence, raw snapshots, responses or results. Run paired offline checks after changing the catalog, policy or evaluator. Version fixture and expectation changes together.

Route every operation through core.security.gateway.authorize. Keep permissions in trusted configuration. Require an audited ALLOW before agent dispatch and preserve mailbox rechecks. Test denial, approval and permitted paths for new rules. Export only sanitized trace documents.

For each approved task

1. Inspect current files and local changes. Confirm prerequisites, scope, risks and acceptance checks. Plan the smallest complete change.
2. Preserve module ownership and existing work. Write typed Python with snake_case functions, PascalCase classes, explicit error types and validated boundary objects. Keep I/O in adapters. Inject providers, clocks and fixtures. Use JavaScript with PascalCase React components and camelCase hooks when Phase 5 arrives.
3. Build the runtime directly without LangChain, LangGraph or CrewAI. Never grant a model execution authority. Use only authorized synthetic fixtures and isolated tools. Keep secrets out of code, output and history.
4. Add positive, negative and failure tests under the relevant test directory. Run focused tests and the applicable suite per [testing strategy](docs/TESTING_STRATEGY.md). Diagnose, fix and repeat until green or blocked. Review security and the final diff.
5. Update contracts, task status and regression cases. Report changes, actual commands and results, gaps and next steps. Never claim unexecuted tests or hypothetical metrics.

Stop for major design decisions. Obtain approval before installing dependencies, using paid services or pushing changes. Never bypass isolation, run destructive commands or contact real accounts. Keep the offline CLI independent of the web stack. Run frontend tests, build and local Playwright checks for dashboard changes.
