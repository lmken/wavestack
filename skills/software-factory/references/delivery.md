# Assignment and change checks

## Decide once

The coordinator sets a minimum risk in trusted storage before assigning work. Classify by behavior first. Recheck the actual diff and raise the floor if effects change. Workers cannot lower it.

| Mode | When | Required before handoff |
| --- | --- | --- |
| Lite | Explicitly approved reversible prose edits in at most two Markdown, text or reStructuredText files | Scope check, focused validation and an independent note naming the reviewer, revision, criteria, evidence and verdict. Keep one targeted recheck. |
| Standard | Default, including ordinary code and uncertain size | Scope check, observed trace, relevant tests, independent review ledger |
| Strict | Authority, money, data loss, security policy, public compatibility breaks or release controls | Standard plus independent domain review, negative cases, rollback or forward recovery evidence and applicable owner gates |

Mark sensitive project prefixes in the optional project.json array `strict_paths`, for example `["db", "ops", "src/ledger"]`. Add these at setup even for a single-person project. Built-in path and text signals can raise the floor. Inspect semantics manually, including changes hidden behind innocent filenames. Use Strict while consequential uncertainty remains. Existing stronger rules always apply.

## Dispatch

Use the trusted project root and its installed scripts. The JSON assignment below wraps a [brief](contracts.md). The coordinator fills it from the tracker and the role's mapped requirements and checks. Use a unique scope per worker, objective including exclusions, actual identities, exact writable files and observable criteria. For delivery, head is the clean starting commit. For independent read-only review, use the candidate commit, empty files and the original builder identity. Give reviewers the subject's risk floor and read-only diff separately. Keep the frozen assignment outside the worker checkout.

```json
{
  "risk": "standard",
  "objective": "Show an empty list message without changing sorting",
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

Send the generated card, applicable local restrictions and evidence locations to the worker. Use the same card on any host. Apply runtime permissions separately. Stop on a conflict, missing authority or an unmapped path. A worker needs only its contract, card and relevant project instructions. Coordinators own the full process.

## Verify actual changes

Run from a trusted baseline with a clean, isolated Git worktree per author. Use a full checkout with history and ordinary Git tracking. The coordinator or CI supplies the expected full candidate commit from the host. Keep the baseline evaluator, registry and assignment outside contributor control. Never execute a candidate-supplied checker in a privileged job.

```sh
python3 .agents/skills/software-factory/scripts/factory.py verify "$ASSIGNMENT" --repo "$WORKTREE" --head "$CANDIDATE" --trace "$TRACE"
```

For Lite omit the trace option. Otherwise use the [trace format](contracts.md) with the final head. The verifier checks the base-to-head change set, index, working files and nonignored new files, counting renames as delete plus add. Uncommitted work blocks certification. Commit authorized changes or reproduce on an isolated clean branch. Preserve unrelated edits. Resolve conflicts by splitting work or having the coordinator issue a replacement assignment. Re-run on the integrated revision with reviewed ownership for each contribution. Never widen a role to cover another worker's files.

Exit zero covers scope and supplied trace consistency only. Run the appropriate tests and [independent review](review.md) separately. Git cannot reconstruct reverted intermediate actions, ignored files, unobserved tool calls or individual authorship in a shared checkout. Where Git is unavailable, capture before and after manifests and check changed names manually. Report automated scope verification as pending.
