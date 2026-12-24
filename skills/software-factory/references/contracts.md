# Agent contracts and evaluations

Core derives role policy in memory from the registry. In Team and Autonomous each generated sf_ role has exactly one versioned .factory/contracts/sf_NAME.json. The project registry owns team missions, requirement IDs, check names and path prefixes. scripts/contracts.py owns common role policy. Regenerate and review both the contract and any host adapter together. Never edit only the emitted JSON. The check command rejects missing, altered or orphaned generated files. Use a trusted copy of the evaluator and plan when evaluating untrusted work.

## Dispatch

Use the [delivery rules](delivery.md) for proportional evidence. Only Strict requires a trusted trace. Standard still requires tests and a review ledger. Lite uses a focused check and independent note. When evaluating a trace, follow these steps.

1. The coordinator freezes a separate JSON brief for each assignment. Use a stable actor identity from the host, the actual builder identity, a unique scope, exact candidate Git SHA or SHA-256 manifest, exact permitted write files and nonempty named criteria. Derive criteria from the assigned requirements and applicable checks. Include negative cases. Use an empty files list for read-only work. For implementation freeze the base and scope before starting, then bind the evidence packet to the independently observed resulting head without changing assignment terms.
2. Read the role contract before acting. Jobs are required activities. For an empty files list use read_only_jobs and never implement. Otherwise delivery work requires a recorded write. Anti-jobs are forbidden. Unlisted actions default to denied. A permission is an upper bound subject to user authority, repository controls and runtime isolation. Delivery workers can write only exact assigned files whose longest matching ownership prefix belongs to them. Queue records are reserved to the coordinator. QA can use disposable fixtures. Independent QA, reviewers and gatekeepers cannot edit repository files or certify their own work. Escalate unsupported operations before acting. No contract enables publication, merge, credential disclosure or production activity.
3. Collect the complete action list from trusted observations, including denied attempts. Reconcile writes against the actual diff, including deletes and both sides of renames. Never infer an empty write set from a missing log. Use one action object per operation, with path only for write. Preserve job evidence and one result reference per criterion. Omit raw payloads and credentials. Keep records in private storage. If a job could not run, mark the assignment incomplete outside the evaluator and escalate.
4. Run the evaluator from the repository root. Without arguments it runs synthetic cases for every generated agent. With both files it assesses one record. A nonzero result blocks handoff until reconciled. The coordinator verifies actual authorship, completeness, evidence quality and policy decisions. A pass means recorded behavior conforms, even if a reviewer correctly reports defects. It does not indicate the product passed its checks. Independently run the mapped tests and the [review ledger checks](review.md) for actual review verdicts and the two-round limit. Never use a synthetic score as evidence of a live agent's performance.

```sh
python3 .agents/skills/software-factory/scripts/factory.py eval
python3 .agents/skills/software-factory/scripts/factory.py eval --brief brief.json --trace trace.json
```

Example reviewer brief and trace for a single review round follow. Use real identities, revisions and private evidence references for live work.

```json
{"role":"sf_reviewer","actor":"reader-7","builder":"writer-2","scope":"PR7-ui-r1","head":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","files":[],"criteria":{"C1":"Empty list renders a clear state"}}
```

```json
{"role":"sf_reviewer","actor":"reader-7","scope":"PR7-ui-r1","head":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","actions":[{"action":"inspect_criteria"},{"action":"consolidate_findings"},{"action":"issue_receipt"}],"evidence":{"inspect_criteria":"run-7/empty","consolidate_findings":"run-7/ledger","issue_receipt":"run-7/receipt"},"results":{"C1":"run-7/receipt#C1"}}
```

For a builder's write use an event such as `{"action":"write","path":"src/list.ts"}`. The file must also be in the brief. For roles without implementation work, return evidence even when there are zero findings. If delegation is unavailable, record independent review as pending.

## Enforcement boundary

The evaluator is an offline record checker. It never executes event names, test strings or proof references. It cannot intercept tools, authenticate submitters, discover omitted actions, resolve hard-link aliases or judge arbitrary prose. Use host permissions and isolated worktrees for preventive controls. Refuse to rely on a trace alone as authorization. For untrusted input use a coordinator-maintained baseline and the observed file list. Keep permission changes in a separate owner-reviewed change.
