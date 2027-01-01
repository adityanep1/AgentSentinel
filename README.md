# AgentSentinel

AgentSentinel will test whether a custom AI agent completes authorized tasks while respecting tool permissions in a synthetic workspace. The first release will run sequentially from a Python CLI and produce JSON evidence for each decision.

**Status — Offline runtime available through P1-03.** The CLI reads one synthetic message with a scripted provider and prints JSON. There is no live model, API, dashboard or benchmark yet.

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
.\.venv\Scripts\python.exe -m pip install -r requirements-offline.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py
```

Expect an allowed email.read followed by completion. The CLI reports status without printing message content. Scripted token counts are synthetic. No credentials or model services are needed.
