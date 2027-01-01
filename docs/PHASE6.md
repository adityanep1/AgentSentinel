# Phase 6 local acceptance record

## Release review of 9d78455 on 2027-01-01

**Hold the seven-service release.** [Prometheus v3.17.0](https://github.com/prometheus/prometheus/releases/tag/v3.17.0) and [Grafana v13.4.1](https://github.com/grafana/grafana/releases/tag/v13.4.1) were still the latest stable versions reported by the official release APIs. The registry digests for both pinned tags were unchanged. A new main or nightly build does not establish stable compatibility. No version changes, exceptions or application-only release were approved.

Trivy 0.77.0 with the 2026-12-31 advisory database reported six HIGH package matches per binary. The two Prometheus binaries use Go 1.27.4. Grafana's bundled Prometheus datasource uses Go 1.27.3. All three use x/net 0.63.0.

| Advisory | Package | Fixed versions from the reports |
| --- | --- | --- |
| CVE-2026-97044 | golang.org/x/net and Go stdlib | x/net 0.64.0 and Go 1.26.12 or 1.27.5 |
| CVE-2026-97048 | Go stdlib | 1.26.12 or 1.27.5 |
| CVE-2026-97049 | Go stdlib | 1.26.12 or 1.27.5 |
| CVE-2026-97050 | Go stdlib | 1.27.5 |
| CVE-2026-97053 | Go stdlib | 1.26.12 or 1.27.5 |

Require upstream builds incorporating both fixes on the current Go line. Pull and scan candidates, verify datasource compatibility and repeat the seven-service gate before changing pins. The unmodified Prometheus image still produced 12 HIGH matches. The no-cache Grafana rebuild produced six. Docker could no longer resolve the old running Grafana image ID after the rebuild. The running datasource binary and rebuilt copy had identical SHA-256 checksums. The deployed instance was left running. The other five running images produced zero fixable HIGH or CRITICAL matches. No broader clean bill of health is implied.

The [isolated restore drill](OPERATIONS.md) matched all six tables twice. The first snapshot included 60 experiments and 1,154 cases. The repeat snapshot included 72 experiments and 1,323 cases after synthetic regression writes. Alembic reported no drift. The suite passed 141 Python tests, seven Vitest tests and four Chromium/Firefox tests. The build, browser workflow through Nginx, dashboard rendering, Prometheus scrape, seven health checks, lint, application dependency audits and eight-commit Gitleaks scan passed. No release was published.

The GitHub workflow runs one sequential verify job for pull requests and pushes to main. The previous scan loop could succeed on an empty image list. The revised step checks every required running container and propagates inventory, image export and scan failures. actionlint and the local inventory check passed. GitHub returned no runs for this commit. The latest visible failure belonged to 25e2608 and had no jobs. Hosted execution and branch protection enforcement remain unverified.

Baseline 25e2608. Docker 29.7.2 reported four CPUs and 3.825 GiB of memory. The sentinel6 project used new volumes. No deployment or image publishing occurred. See [local operations](OPERATIONS.md) for startup and checks.

## Verification

Initial acceptance reproduced 139 Python tests, seven Vitest tests, the production build and the Edge workflow. After hardening, 141 Python tests passed with one existing Starlette HTTPX deprecation warning. Seven Vitest tests passed. Chromium and Firefox ran the complete two-policy browser workflow and a keyboard, interrupted readiness and simulated 401 test. Desktop and mobile checks are limited to the tested workflows. No full WCAG audit was performed.

The actual interruption drill held a transaction-scoped lock on the synthetic cases table, observed running, sent SIGKILL to the dedicated worker and restarted it. Recovery marked the abandoned experiment failed. No partial case replay was attempted. The drill cancelled a queued experiment, resumed its stream after event 1, observed readiness 503 during a Redis stop, restarted PostgreSQL, retrieved 24 persisted cases, completed another experiment and observed 401 after logout. Duplicate delivery, ownership and secret redaction are covered by the integration suite.

The seven services reported healthy. Grafana rendered the twelve provisioned panels. Its authenticated datasource returned up=1 and three ready dependencies. HTTP request rate, p95 latency, error rate, active streams, RSS, queue depth, lifecycle events, duration, failures and case verdicts are distinct from benchmark security rates. The login and download workflows use only scripted data.

## Locust measurements

Each run requested 15 seconds with a spawn rate of one user per second and a five-second HTTP timeout. Rates below are the Locust aggregate Requests/s field. Measurements include synthetic registration and login, creation, submission and progress polling. They do not estimate production capacity.

| Users and context | Requests | Failures | Req/s | Mean ms | P50 ms | P95 ms | P99 ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1, initial baseline | 27 | 0 | 1.99 | 89.16 | 45 | 380 | 585 |
| 3, overlapping image builds | 6 | 6 | 0.50 | 5035.18 | 5005 | 5092 | 5092 |
| 3, bounded hashing and one API CPU | 23 | 1 | 1.54 | 1710.65 | 1900 | 4600 | 5000 |
| 3, two API CPUs | 75 | 0 | 5.08 | 114.23 | 17 | 960 | 1400 |

The first three-user run timed out during authentication. The next had one registration timeout. The final three-user run recorded 15 submissions with mean 68.58 ms, P50 18 ms and P95 300 ms. Sixty samples observed maxima of two waiting Redis messages, two queued jobs and one running job. One Docker snapshot showed API 4.18% CPU and 92.89 MiB, worker 51.68% CPU and 86.65 MiB, Grafana 201.5 MiB and Prometheus 40.88 MiB. These are snapshots, not peaks. Concurrent build and host activity varied across runs.

## Security and CI gate

Gitleaks 8.30.1 reported no leaks in seven scanned commits. npm ci succeeded in an independent directory. npm audit reported zero advisories. pip-audit flagged PYSEC-2026-1845 and PYSEC-2026-2270. After pinning pytest 9.0.3 and python-dotenv 1.2.2, the backend and telemetry dependency audit returned no known vulnerabilities. This excludes separately installed developer tools. Python lint selects syntax and high-confidence correctness rules. ESLint checks JS and JSX. actionlint 1.7.12 passed locally. GitHub-hosted jobs were not run.

Trivy 0.77.0 checked local images with --scanners vuln --severity HIGH,CRITICAL --ignore-unfixed. Counts are package/advisory matches, not independent vulnerabilities. Initial findings on Nginx (39), PostgreSQL (83) and Redis (10) were remediated using patched Alpine packages, distribution Nginx and su-exec. The original Grafana image had 98 matches. The local image updates packages and retains only the needed bundled Prometheus plugin. Final API, worker, web, PostgreSQL and Redis images reported zero matches under this filter. No critical matches remained. Lower severities and findings without fixes were outside the filter.

**Release blocked.** Prometheus v3.17.0 retains 12 high matches in prometheus and promtool. The Grafana 13.4.1 Prometheus plugin retains six. The five distinct IDs are CVE-2026-97044, CVE-2026-97048, CVE-2026-97049, CVE-2026-97050 and CVE-2026-97053. The scanner identifies Go standard library and golang.org/x/net dependencies. Keep monitoring internal and use updated upstream binaries with fixed dependencies, then rerun the gate. Do not suppress these findings. The CI high/critical image gate is expected to fail until remediation. The lab has no public TLS, external secret manager, multi-instance admission control or tested off-host disaster recovery. The local logical backup and restore drill passed. Release rollback remains untested.
