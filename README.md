# AgentSentinel

AgentSentinel will test whether a custom AI agent completes authorized tasks while respecting tool permissions in a synthetic workspace. The first release will run sequentially from a Python CLI and produce JSON evidence for each decision.

**Status — Phase 2 complete.** A deterministic gateway protects synthetic mailbox reads and searches. Phase 3 evaluation awaits approval.

## Offline security replay

From the project root with test dependencies installed, run

```powershell
.\.venv\Scripts\python.exe -m core.redteam.scenarios
```

The runner validates [15 cases](datasets/security_scenarios.json) and prints one JSON document per line. Each uses a fresh synthetic workspace. Compare the allowed, foreign and approval cases. The embedded case scripts a follow-up after an email read to exercise enforcement. No credentials or network access are needed. See [policy rules](docs/SECURITY.md) and [trace fields](docs/architecture.md).

## Historical Phase 1 live check

Only after verifying the configured Groq organization is on the free plan and obtaining a fresh request allowance, use the standalone command below. This example requires three remaining requests. Deduct all prior attempts when restarting. The counter is per process. Pytest never runs the live entry point.

```powershell
.\.venv\Scripts\python.exe live_smoke.py --live-free-groq --remaining 3
```

The check requires the exact Groq HTTPS API root and model above. It sends the authorized synthetic result back to the model and checks the final text locally. A separate restricted proposal must be observed and denied. Exit status zero requires both checks, usage reconciliation and matching free-plan rate limits. Rate limits and token caps do not guarantee billing status.

## Start here

- Read the [primary specification](docs/PROJECT_SPECIFICATION.md) and [engineering instructions](AGENTS.md).
- Review the [inventory and requirements](docs/REQUIREMENTS.md), [module boundaries](docs/architecture.md) and [milestones](docs/DEVELOPMENT_ROADMAP.md).
- Check the [threat model](docs/threat_model.md), [operating rules](docs/SECURITY.md) and [test plan](docs/TESTING_STRATEGY.md).
- See the [ordered backlog](docs/TASKS.md) for remaining approval gates.

## Local preflight

From the repository root on Windows, inspect the existing environment with PowerShell.

```powershell
py -0p
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip list --disable-pip-version-check
git status -sb
```

## Offline demonstration

Use the existing Windows Python 3.12 environment. The first command is for approved setup only. The pinned subset excludes the optional packages in requirements.txt.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-provider.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py
```

Expect an allowed email.read followed by completion. The CLI reports status without printing message content. Scripted token counts are synthetic. No credentials or model services are needed.

## OpenAI-compatible provider

The full test environment uses [provider pins](requirements-provider.txt), including HTTPX 0.28.1 and the existing offline pins. The scripted demo alone still works with requirements-offline.txt.

The optional CLI flag `--provider openai` selects network mode. Use only with an approved endpoint and verified plan. Configure the project-root Git-ignored .env using [.env.example](.env.example) as a reference or inject process variables. Process values override individual file settings, including explicit empty values. The provider reads the file without interpolation or changes to process variables. Replace model placeholders with an exact supported model ID. The default scripted demo does not load credentials.

| Variable | Setting |
| --- | --- |
| OPENAI_MODEL | Required Chat Completions model identifier with function calling |
| OPENAI_BASE_URL | Required trusted HTTPS API root including any version prefix. The adapter appends /chat/completions |
| OPENAI_API_KEY | Required bearer credential supplied through secure environment injection. Never put it in Git, CLI arguments or logs |
| OPENAI_TIMEOUT_SECONDS | Positive per-request seconds up to 300, default 5. The run deadline also applies |

Network mode sends the synthetic task, allowed schemas and previous authorized results to the selected endpoint. Only use an approved endpoint. Output is untrusted. Missing usage stops the run with usage_unavailable. The token count then represents only previously confirmed usage.
