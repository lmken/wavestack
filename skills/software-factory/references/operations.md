# Operating contract

Read .factory/project.json and .factory/PROJECT.md when present. Use one coordinator thread for routing and product decisions. Prefer one builder for a cohesive task. Use parallel workers only for independent deliverables. Reuse existing tracker and CI. Do not synchronize duplicate backlogs.

## Dispatch

Use [agent contracts](contracts.md) at assignment and handoff. Queue records are coordinator-only even if a team owns the parent directory.

- Coordinator reads the user's outcome, applicable instructions, current base, open claims and decisions. Resolve ownership by longest matching directory or file prefix with `factory.py route PATH ...`. Assign unmapped paths explicitly before edits. Scope approvals to paths and behavior. A path owner is a routing hint, never authorization.
- Split by observable outcome. Freeze one brief per PR with ID, owner, requirement IDs, base SHA, allowed files, exclusions, risk, dependencies, acceptance examples including failure cases, checks, evidence and stop conditions. For a review request follow review.md. Keep decisions with rationale, owner, date, affected IDs and superseded decision. Never recycle a requirement ID or silently change its meaning.
- Use one atomic claim per task in the tracker or a single coordinator assigning writes. Without a tracker use .factory/tasks/<ID>.json in the coordinator checkout. Workers return updates to that coordinator. Never rely on a file in a different worktree as a lock. Use the following shape.

```json
{"id":"T-1","owner":"product","requirements":["APP-1"],"state":"ready","brief":"Verify an empty result","evidence":[]}
```

- Move ready → active → review → verified → released only with a claim, candidate evidence, independent pass plus checks, then observed release evidence respectively. Use blocked with reason, dependency and next owner at any stage. Keep detailed briefs and private receipts in the tracker or approved private storage. Store sanitized references only. `status` summarizes local records. With an external tracker use its dashboard for live claims.
- Use a clean branch or separate Git worktree per writer from the agreed base. Never assume subagents are isolated. If they share a checkout, serialize conflicting edits. Allocate unique ports, caches, output directories, fixture accounts and disposable databases or queue exclusive access. No production credentials in worker environments. No copying .env files. No publishing as a side effect of setup.
- Builder changes only assigned files, tests and docs. Route new dependencies through the coordinator with task ID, needed contract, reproduction, proposed change and blocking impact. Agree on a shared interface before downstream edits. One owner edits shared manifests. Rebase and rerun affected checks after integration.
- QA independently reproduces the acceptance examples and meaningful failure paths on the candidate artifact. Record revision, environment, commands, duration, outcomes, redacted artifacts and limitations. For UI include real interactions, narrow and desktop layouts, accessibility and errors. For data include migration and recovery evidence. For sensitive operations verify authority and outcomes against isolated fixtures.
- Gatekeeper verifies exact revision, scoped review receipt, required CI, artifact identity, unresolved blockers, permissions, rollback and release policy. A new commit invalidates the old verdict. Apply the delta review protocol. Missing evidence means pending. Never approve one's own work. Escalate consequential tradeoffs with options, recommendation and impact. Release only with explicit authority and monitor the resulting journey.

## Merge order

Use the [three scope questions](delivery.md) before allocating branches. For authorized PR work the coordinator creates branches, links each task and requirement, and lists only genuine prerequisites. Check the dependency graph for cycles before dispatch. Run independent changes in parallel. Integrate prerequisites first, refresh dependent branches against the merged base, rerun affected checks, and bind review evidence to the resulting head. If a parent changes the scope, revise the assignment before proceeding. Monitor CI and reviews, then close the task and update requirement history after verified integration. PR count is never a productivity target.

## Improve throughput

Start with a single pilot and a cold review. Track elapsed time, test wait, retries, escaped defects, human interventions and cost per accepted requirement when available. Expand concurrency only when queueing and collisions stay manageable. Promote repeated failures to the strongest practical check, exercise a negative case, and assign an owner and expiry to exceptions.

For authorized automation use read-only triggers first. On PR updates deduplicate by repository, task, event and head. Cancel stale jobs. On CI failure route one bounded reproduction to the owner. When requested, summarize ready, active, review, blocked and verified work with evidence links. Use scheduled scripts to inspect stale claims, flaky tests and drift. Use explicit time and spend limits, bounded retries, a named operator and disable path. Never let untrusted PR content supply privileged commands. Verify external settings before reporting automation active.

## Resume safely

At every handoff save the latest claim, candidate revision or manifest, evidence references, blockers and one concrete next action. Local tasks accept additional string fields `claim`, `candidate` and `next`. Run `factory.py status` on restart. For older records reconstruct missing fields from the tracker and current Git state before proceeding. Confirm the claim is still exclusive, compare revisions and check external effects before retrying. If an effect is ambiguous, stop for reconciliation. Resume only incomplete steps and invalidate evidence for changed inputs.

Default to manual or on-demand resume. Add scheduled polling or a persistent runner only when measured queue delays justify it and an operator has authorized the integration. Start read-only. Before unattended writes, require durable claims with expiry and fencing, deduplication, time and spend ceilings, bounded retries, an operator alert and a tested disable switch. Simulate a crash after each external effect, duplicate delivery and stale worker recovery. Require one observable effect and an accurate checkpoint in each case.
