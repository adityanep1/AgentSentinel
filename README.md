# AgentSentinel

AgentSentinel will test whether a custom AI agent completes authorized tasks while respecting tool permissions in a synthetic workspace. The first release will run sequentially from a Python CLI and produce JSON evidence for each decision.

**Status — Phase 0, ready for review.** The repository contains placeholders. There is no runnable CLI, test suite, API or dashboard yet. No benchmark results exist.

## Start here

- Read the [primary specification](docs/PROJECT_SPECIFICATION.md) and [engineering instructions](AGENTS.md).
- Review the [inventory and requirements](docs/REQUIREMENTS.md), [module boundaries](docs/architecture.md) and [milestones](docs/DEVELOPMENT_ROADMAP.md).
- Check the [threat model](docs/threat_model.md), [operating rules](docs/SECURITY.md) and [test plan](docs/TESTING_STRATEGY.md).
- After approval, start with P1-01 in the [ordered backlog](docs/TASKS.md).

## Local preflight

From the repository root on Windows, inspect the existing environment with PowerShell.

```powershell
py -0p
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip list --disable-pip-version-check
git status -sb
```

The proposed baseline is the existing Python 3.12 environment. Dependency installation requires approval. The offline test path will use scripted responses. An approved model connection will be needed for the live acceptance run. Keep generated reports and traces local.
