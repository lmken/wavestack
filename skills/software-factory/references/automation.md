# Autonomous operation

Only enable this with an authorized external runner and `--level autonomous`. Setup never starts a daemon.

## Before waking an agent

Use event filters and scripts for routing, lint, drift checks, test selection and status updates. Coalesce bursts on the latest revision. Reuse evidence only for identical scope, revision, inputs, environment and policy within its validity window. Retain required checks and independent review. Send only unresolved decisions to a model.

For unattended runs have the trusted coordinator call
`python3 .agents/skills/software-factory/scripts/factory.py activate "$EVENT"` with a snapshot from the host, for example

```json
{"repo":"sample","scope":"T-1","job":"review","revision":"r1","current":"r1",
 "inputs":"policy2-evidence3","action":"review","claimed":false,"attempts":0,
 "limit":2,"reserve_cents":25,"job_left_cents":75,"org_left_cents":500}
```

Use immutable revision IDs and a digest of meaningful inputs including event kind, evidence and policy. Exclude delivery timestamps. Derive actions from trusted state. Use `idle` for no work, `resolved` for a completed deterministic step, `work` for unresolved judgment and a separate `review` job for outstanding independent review. Count attempts across redeliveries. Retry only known safe transient failures within the existing review limits.

- Parse JSON on success. A command error or unknown decision holds work. Only `ready` permits attempting a claim. `skip` ends this delivery quietly. `hold` checkpoints blocked work and alerts the operator once. No decision grants merge approval.
- The returned key covers repo, scope, job, revision and inputs. Set `claimed` from durable active or completed records when known. Before launch atomically claim the key, recheck freshness and attempt limits, and reserve the run ceiling against both remaining balances. A losing claimant exits. Reconcile actual usage and release unused funds. Keep attempts and spend across restarts. The CLI is stateless. The host must enforce claims, timeouts, token caps and spend limits.
- Set operator-approved job and organization window budgets in USD cents before enabling automation. Reserve enough for required verification. If pricing or enforcement is unavailable, use supervised operation. Pause on exhaustion and preserve unresolved gates.
- Supply the short dispatch card, relevant diff and bounded failure excerpts with links for deeper inspection. Choose the least expensive model demonstrated by role and risk benchmarks to meet the quality floor. Escalate uncertain or consequential cases to a qualified reviewer. Never trade away tests, security checks, independent review or owner approval.
