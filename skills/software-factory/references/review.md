# Independent, finite review

Lite uses one short note covering scope, head, checks, reviewer, findings and disposition. The same independence, safety and two-round limits apply. Standard and Strict use the full ledger below.

## Freeze before reading the implementation

Coordinator records a scope ID and immutable packet in the PR or tracker. Include base and head SHAs (or a content manifest for dirty work), requirement IDs, changed paths, related read-only dependencies, acceptance cases, failure modes, explicit exclusions, required checks and risk policy. Use the requested scope. For a general PR review default to changed behavior and directly affected contracts. Inventory the complete diff first. Resolve material ambiguity before judging. Record decisions already made. Never silently expand the assignment.

During scope freeze, apply the [three scope questions](delivery.md). Confirm each changed path traces to the primary outcome, prerequisites are explicit, the intermediate state works and recovery is feasible. Report concrete scope violations with the other findings. Size alone cannot block a PR or reopen a resolved review.

## Round one

Delegate to a fresh reviewer who wrote none of the change. Give only the packet, relevant source and evidence, without builder conclusions. Use separate reviewers for distinct high-risk concerns with non-overlapping criteria. No edits. Require one complete pass across every assigned criterion. Verify evidence independently where possible. Report PASS, CHANGES or INCOMPLETE per criterion with proof or missing check. No finding quota.

Block only a demonstrated violation of an agreed criterion or mandatory policy introduced or exposed by this change. Each finding needs stable ID, criterion, file and location, failing input or reproduction, expected and observed behavior, impact and smallest acceptance test. Consolidate duplicate root causes across reviewers. Style preferences, speculative risks, inherited unrelated defects and optional improvements go into a separate follow-up list. Immediately escalate credible critical harm even outside scope as a separate safety hold. Never suppress material evidence to meet a round limit.

## Recheck and stop

Coordinator publishes one consolidated ledger. Mark each finding open, fixed with proof, duplicate of an ID, or dismissed with rationale and decision owner. Freeze this list. Reuse the independent reviewer when possible. Give them the prior receipt, new head, precise intervening diff and test results. Verify only open IDs, previously blocked checks and regressions caused by that delta. Do not rescan unchanged code for fresh objections. Reopen a resolved ID only with new contradictory evidence. Route a missed pre-existing concern separately. A material scope change requires a new explicitly bounded packet. Never carry a pass over an unseen commit.

Default budget is one full pass plus one targeted recheck. If an ID remains unresolved, evidence is missing or a new regression appears, stop and return the finite decision to the coordinator with owner and next action. No automatic third cycle, waiver or merge. When all criteria pass and no hold remains, close the review. A repeated request on the identical scope and head returns the existing receipt unless new evidence or an explicit fresh review is requested.

Use this handoff format in private evidence or the PR when authorized.

```text
Scope / base / head / previous head / round
Builder / independent reviewer / assigned criteria / exclusions
Criterion → PASS | CHANGES | INCOMPLETE → evidence
Finding ID → criterion → reproduction → impact → closure test → disposition
Delta inspected / deferred items / safety holds
Verdict / unresolved IDs / owner and next action
```

Example: R1 finds F1 and F2 caused by the same missing empty state. Keep F1, link F2 as duplicate. R2 tests the empty state and the new rendering branch. An unrelated typography preference is deferred. If the branch breaks populated results, stop with that regression and a named owner. If both states pass and all checks are complete, close.

## Mechanical receipt check

Keep an immutable packet and append-only receipts outside the candidate in trusted storage. Run `python3 <skill>/scripts/review.py PACKET CURRENT_HEAD FIRST [SECOND]` with the independently observed full Git hash or SHA-256 manifest digest. Supply all rounds in order for a given scope. Use a separate packet per independent assignment. Example JSON files for packet and first receipt follow.

```json
{"scope":"PR7-ui","base":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","head":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","builder":"ui-1","criteria":{"C1":"Empty list renders a clear state"},"brief":"Review list rendering only, test empty fixture, exclude sorting"}
```

```json
{"scope":"PR7-ui","head":"bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb","reviewer":"cold-1","results":{"C1":{"status":"CHANGES","proof":"Empty fixture renders blank"}},"findings":{"F1":{"criterion":"C1","state":"open","proof":"List line 8 returns null for [], expect empty label"}},"holds":[]}
```

Second receipt adds previous (first head) and delta (evidence reference). Carry forward all criteria with proof, mark F1 fixed or dismissed with evidence, and include regression evidence in the regression field for any new ID. Preserve safety holds until a separate authorized resolution is recorded. Only PASS exits zero. This checks record consistency. The coordinator verifies actual independence, evidence, hold resolution, scope integrity and round history against trusted storage. Never use a contributor-supplied ledger alone for merge authorization.
