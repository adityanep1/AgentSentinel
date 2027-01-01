# Phase 6 local acceptance record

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

**Release blocked.** Prometheus v3.17.0 retains 12 high matches in prometheus and promtool. The Grafana 13.4.1 Prometheus plugin retains six. The five distinct IDs are CVE-2026-97044, CVE-2026-97048, CVE-2026-97049, CVE-2026-97050 and CVE-2026-97053. The scanner identifies Go standard library and golang.org/x/net dependencies. Keep monitoring internal and use updated upstream binaries with fixed dependencies, then rerun the gate. Do not suppress these findings. The CI high/critical image gate is expected to fail until remediation. The lab has no public TLS, external secret manager, multi-instance admission control or tested disaster recovery. Backup and rollback are documented only.
