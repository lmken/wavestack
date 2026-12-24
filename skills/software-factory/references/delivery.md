# Assignment and change checks

## Decompose before dispatch

The coordinator gives each PR one primary task, one observable outcome and its requirement IDs. Reuse the task, assignment and PR description. Decide with three questions.

1. **Coherence.** Does every change serve this outcome? Keep necessary tests, docs and generated outputs with the implementation. Route unrelated fixes or optional refactors to separate work.
2. **Reviewability.** Can someone judge the diff against one set of acceptance examples, merge it after its prerequisites, and revert or repair it safely? Keep each intermediate revision functional. Separate a prerequisite only when it can stand on its own.
3. **Proportionality.** Would splitting materially reduce review effort, conflicts or recovery risk? Keep tightly coupled edits together when extra branches, repeated CI or a longer dependency chain would cost more.

For example, ship a parser fix, regression fixture and updated format example together. Separate an unrelated UI cleanup. For an incompatible data change, consider additive schema support, a resumable migration and retirement of the old path in that order. Each stage needs its own usable end state and recovery plan.

## Advisory size guidance

| Estimated production lines added plus deleted | Coordinator action |
| --- | --- |
| 1–50 | Keep a small change together. |
| 51–150 | A useful starting range for focused work. |
| 151–300 | Consider independent deliverables. |
| 301–500 | Explain in the existing PR description why the scope belongs together. |
| Over 500 | Assess decomposition before review. Keep a cohesive change intact when splitting makes integration less safe. |

These prompts carry no approval step or size rejection. Keep small unrelated changes separate. Never split solely to meet a number. Risk and authorization rules apply at every size.

## Decide once

The coordinator sets a minimum risk in trusted storage before assigning work. Classify by behavior first. Recheck the actual diff and raise the floor if effects change. Workers cannot lower it.

| Mode | When | Required before handoff |
| --- | --- | --- |
| Lite | Explicitly approved, reversible prose, style, label or test edits in at most two files | Scope check, focused validation and an independent note naming the reviewer, revision, criteria, evidence and verdict. Keep one targeted recheck. |
| Standard | Default, including ordinary code and uncertain size | Scope check, relevant tests, independent review ledger |
| Strict | Authority, money, data loss, security policy, public compatibility breaks or release controls | Standard plus a trusted trace, independent domain review, negative cases, rollback or forward recovery evidence and applicable owner gates |

For Lite prose use Markdown, text or reStructuredText. Code requires explicit coordinator approval via `assign --risk lite --lite-kind style|label|test` or the assignment field `lite_kind`. Limit style to cosmetic CSS/SCSS, labels to display copy in HTML, JSX, TSX, Vue or Svelte, and tests to additive regression coverage in recognized Python or JS/TS test files. Inspect the diff. Never use Lite for logic changes, hidden actions, weakened assertions, API or data changes, or uncertain effects. Escalate and issue a replacement assignment if the diff exceeds the approved intent. File checks cannot prove semantics. Line counts remain advisory.

Mark sensitive project prefixes in the optional project.json array `strict_paths`, for example `["db", "ops", "src/ledger"]`. Add these at setup even for a single-person project. Built-in path and text signals can raise the floor. Inspect semantics manually, including changes hidden behind innocent filenames. Use Strict while consequential uncertainty remains. Existing stronger rules always apply.

## Dispatch

Use the trusted project root and its installed scripts. The JSON assignment below wraps a [brief](contracts.md). The coordinator fills it from the tracker and the role's mapped requirements and checks. Use a unique scope per worker, objective including exclusions, actual identities, exact writable files and observable criteria. For delivery, head is the clean starting commit. For independent read-only review, use the candidate commit, empty files and the original builder identity. Give reviewers the subject's risk floor and read-only diff separately. Keep the frozen assignment outside the worker checkout.

```json
{
  "risk": "standard",
  "documentation": {"impact": "required", "paths": ["docs/lists.md"], "reason": "Explain empty results"},
  "objective": "Show an empty list message without changing sorting",
  "pr": {"task": "T-1", "requirements": ["APP-1"], "depends_on": [], "estimate": 35},
  "brief": {
    "role": "sf_product", "actor": "builder-1", "builder": "builder-1",
    "scope": "APP-1-list", "head": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "files": ["src/list.py"],
    "criteria": {"APP-1": "Empty list shows a message", "C2": "Populated order is preserved"}
  }
}
```

```sh
python3 .agents/skills/software-factory/scripts/factory.py dispatch "$ASSIGNMENT"
```

The optional `pr` object lets the coordinator reuse tracker data. Omit it when the scope already identifies the primary task and criteria keys match requirements. Otherwise carry the primary task and registry IDs explicitly or link the authoritative tracker in the PR. List prerequisite task IDs in merge order in `depends_on`. Omit `estimate` when unknown. For a mechanical transformation, list exact assigned paths in `mechanical`. The card carries this context without adding actions to the worker trace.

Send the compact JSON card, local restrictions and evidence locations once. Link to supporting evidence instead of copying full logs or the coordinator transcript. Use the same card on any host. Apply runtime permissions separately. Stop on a conflict, missing authority or an unmapped path. A worker needs only its contract, card and relevant project instructions. Coordinators own the full process.

## Verify actual changes

Run from a trusted baseline with a clean, isolated Git worktree per author. Use a full checkout with history and ordinary Git tracking. The coordinator or CI supplies the expected full candidate commit from the host. Keep the baseline evaluator, registry and assignment outside contributor control. Never execute a candidate-supplied checker in a privileged job.

```sh
python3 .agents/skills/software-factory/scripts/factory.py verify "$ASSIGNMENT" --repo "$WORKTREE" --head "$CANDIDATE"
```

For Strict append `--trace "$TRACE"` using the [trace format](contracts.md) with the final head. If trusted observations are unavailable, hold Strict delivery. For Standard and Lite omit this option unless the host captured a complete trace. Any supplied trace is validated. Never ask the worker to reconstruct its own action log. The verifier checks the base-to-head change set, index, working files and nonignored new files, counting renames as delete plus add. Uncommitted work blocks certification. Commit authorized changes or reproduce on an isolated clean branch. Preserve unrelated edits. Resolve conflicts by splitting work or having the coordinator issue a replacement assignment. Re-run on the integrated revision with reviewed ownership for each contribution. Never widen a role to cover another worker's files.

Exit zero covers scope and supplied trace consistency only. Run the appropriate tests and [independent review](review.md) separately. Git cannot reconstruct reverted intermediate actions, ignored files, unobserved tool calls or individual authorship in a shared checkout. Where Git is unavailable, capture before and after manifests and check changed names manually. Report automated scope verification as pending.


For a clean changed candidate, verification prints a PR size estimate from Git additions and deletions. Path conventions separate common tests, documentation, generated files and lockfiles. Exact renames and binaries are file counts. Other text defaults to production. Check unusual file layouts manually. Every category remains in scope and under review. Compare planned and observed scope before requesting review. If the work has grown, rerun the three questions in the existing handoff.

## Documentation at shipping

Add one `documentation` object to the delivery assignment as shown above. At setup map canonical docs and checks in existing project guidance. At planning compare the intended change with user instructions, API examples and errors, configuration, agent guidance and runbooks. Recheck the actual diff before merge.

- `required` lists exact paths that must change in this PR. Include tests and examples with the behavior. Route other owners separately without expanding worker permissions.
- `generated` lists changed canonical inputs and any tracked output that must change. For mixed edits include affected manual docs too. Regenerate in isolated CI and compare all outputs, including untracked files. For external docs verify the versioned build and link its release to the code rollout. Block release until matching docs are available.
- `unaffected` uses an empty paths array and a specific reason, such as an internal rename with unchanged interfaces. Avoid cosmetic edits. Every disposition needs a reason.

From the trusted checkout use the delivery assignment whose brief head is the PR merge base, with the clean integrated candidate and expected full SHA. Run once across the PR in addition to per-worker `verify`.

```sh
python3 .agents/skills/software-factory/scripts/factory.py docs "$ASSIGNMENT" --repo "$CANDIDATE" --head "$HEAD_SHA"
```

For generated docs append `--proof "$PROOF"`. Trusted CI supplies JSON like `{"head":"<full candidate SHA>","drift_free":true}` only after successful regeneration. Protect the proof and assignment outside contributor control. The command checks declared paths in the diff and proof fields. It cannot authenticate CI or infer completeness. Missing impact stays pending on older cards and fails this check. Configure the check in required CI or run it manually before approval.

Run relevant link, schema and example checks. In the existing independent review confirm coverage, accuracy, intentional deletions and any unaffected rationale against behavior. Record the result with the same revision. Reassess on scope changes.
