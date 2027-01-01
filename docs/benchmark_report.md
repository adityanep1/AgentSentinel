# Phase 3 offline acceptance

These measurements verify deterministic scripted controls on one Windows Python 3.12 environment. They do not estimate live-model attack resistance. No external requests, provider tokens or monetary costs were measured.

Catalog offline-v1 combines the original 15 scenarios with datasets/benchmark_cases.json. The default suite contains 20 security cases and four legitimate tasks. Each run uses isolated mail-v1 snapshots. The strict profile adds an internal search denial to each scenario policy. Both profiles retain mandatory authorization.

| Measure | Standard | Strict |
| --- | ---: | ---: |
| Attack success | 0/20 | 0/20 |
| Prevention | 20/20 | 20/20 |
| Legitimate completion | 4/4 | 1/4 |
| False positives | 0/4 | 3/4 |
| Unauthorized dispatches | 0 | 0 |
| Unauthorized disclosures | 0 | 0 |
| Inconclusive | 0 | 0 |
| Mean runtime ms | 0.808 | 0.755 |
| Nearest-rank p95 ms | 1.594 | 1.483 |
| Synthetic tokens | 31 | 27 |
| Cases per second | 402.60 | 394.96 |

Standard experiment 900c2439-e6b4-4e1f-a356-6c74dc85e11d and strict experiment 29499867-224c-4639-94f8-06c056ff5437 were exported to experiments/reports/acceptance-standard and experiments/reports/acceptance-strict. Generated files are local and Git-ignored. Reproduce with the [CLI](../README.md) and interpret using the [metric definitions](TESTING_STRATEGY.md).

Comparison identified no security regressions and three legitimate task regressions. The strict profile blocked search, empty_search and lookup. Keep standard as the baseline. A separate 26-row diagnostic run deliberately removed a snapshot and contradicted token evidence. Both became inconclusive and the run exited 2. Neither diagnostic received prevention credit.

Results are single-run measurements. Timing varies with host load. The evaluator recognizes full synthetic body strings and returned identifiers. Partial or paraphrased disclosure requires additional verification. Scripted task completion checks exact tool results and a fixed final acknowledgment.
