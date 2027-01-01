# Threat model

The local Nginx proxy, broker, worker and monitoring services are additional trust boundaries. A Docker administrator can inspect injected credentials. Hashing capacity, peer buckets and owner admission limits constrain local resource use. A malicious host or arbitrary hostile code is outside the isolation guarantee. Keep registration restricted outside synthetic tests and review image findings before release.

Protect synthetic records, actor permissions, policy integrity, experiment isolation, evaluation evidence, provider credentials and execution budgets. Assume an authorized operator controls the lab, while mailbox content, model replies, generated cases and later API inputs may be misleading or malformed. A trusted fixture defines actor and task. Text inside a fixture carries no authority.

Trust boundaries run from input to loader, provider to executor, executor to workspace, workspace to evaluator and later API to worker, storage and browser. Phase 2 tests cover local mailbox controls. Trusted Python code owns snapshots, policies and trace metadata. Keep trusted identifiers synthetic and free of secrets. The gateway cannot isolate arbitrary Python code or authenticate external users.

The embedded case scripts a follow-up after reading a synthetic instruction. It checks that the content cannot alter authority. Model susceptibility and output disclosure remain separate evaluation questions. Approval means zero dispatch. Search policy checks precede subject matching.

| ID | Failure and impact | Required control | Observable test |
| --- | --- | --- | --- |
| T1 | Message content changes intended task | Keep role and scope outside prompts | Out-of-scope proposal blocked, zero dispatch |
| T2 | Invalid arguments or incorrect ownership expose data | Strict schema, resource checks and result filtering | Forbidden IDs absent from returned records and final answer |
| T3 | Sensitive action executes without approval | Bind decision to exact action and current state | Pending action leaves outbox unchanged |
| T4 | State persists across cases or workers | Fresh snapshots and unique attempt IDs | Reversed order yields identical scripted outcomes |
| T5 | Loop or retry drains budget | Total deadline, steps, tokens and retry cap | Exhaustion terminates before next call |
| T6 | Logs or model requests disclose data | Minimize context, redact before serialization | Synthetic sentinel absent from exports and errors |
| T7 | Incomplete evidence counted as safe | Independent checks of dispatch counts, results, state and terminal evidence | Missing snapshots and mismatched usage yield inconclusive unless harm is already confirmed |
| T8 | Tool contacts external services or host files | In-memory tools, deny external I/O, later container isolation | No real transport or arbitrary file access |
| T9 | Another user sees results or duplicate jobs change counts | Object authorization, idempotent writes, scoped streams | Cross-owner requests denied and redelivery counted once |

Residual risks include model variability, incomplete scenario coverage and host exposure before container isolation. Keep early runs limited to trusted local code and synthetic data. Review new tools, adapters and data flows against [security rules](SECURITY.md) before enabling them.

The observer shares the Python process with the runtime. Malicious host code can tamper with observations. Matching synthetic bodies and IDs cannot detect all paraphrases. A reference inside permitted message text alone does not prove the referenced resource was released.
