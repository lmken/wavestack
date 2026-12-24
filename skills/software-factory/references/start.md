# First delivery

This runnable shell example uses Python 3.10+, Git and a disposable repository. Start in the software-factory skill directory. It demonstrates Standard delivery on Generic Core. The last step uses a synthetic reviewer to exercise the ledger only. Never use that receipt for real work.

```sh
set -eu
tool="$PWD/scripts/factory.py"
tmp=$(mktemp -d)
git init -q "$tmp/demo"
cd "$tmp/demo"
git config user.name Fixture
git config user.email fixture@example.org
python3 "$tool" example > "$tmp/plan"
python3 "$tool" setup "$tmp/plan"
python3 "$tool" setup "$tmp/plan" --apply
sf() { python3 .agents/skills/software-factory/scripts/factory.py "$@"; }
mkdir src tests
touch tests/__init__.py src/__init__.py
echo 'def label(items): return ", ".join(items)' > src/result.py
printf '%s\n' 'from src.result import label' 'assert label([]) == "No results"' 'assert label(["A"]) == "A"' > tests/check.py
git add .
git commit -qm baseline
git switch -qc fix-empty
sf assign APP-1 src/result.py --actor builder --scope FIX-1 --docs-reason "No published copy in this fixture" > "$tmp/task"
sf dispatch "$tmp/task"
if python3 -B -m tests.check 2>"$tmp/failure"; then exit 1; fi
grep -q AssertionError "$tmp/failure"
echo 'def label(items): return ", ".join(items) or "No results"' > src/result.py
python3 -B -m tests.check
git commit -qam "Explain empty results"
head=$(git rev-parse HEAD)
sf verify "$tmp/task" --repo . --head "$head"
sf docs "$tmp/task" --repo . --head "$head"
sf packet "$tmp/task" --head "$head" > "$tmp/packet"
printf '{"scope":"FIX-1","head":"%s","reviewer":"fixture","holds":[],"results":{"APP-1":{"status":"PASS","proof":"synthetic example"}},"findings":{}}\n' "$head" > "$tmp/receipt"
python3 .agents/skills/software-factory/scripts/review.py "$tmp/packet" "$head" "$tmp/receipt"
git switch -q -
git merge --ff-only "$head"
```

## Real repositories

Start with a clean branch and a trusted copy of this skill outside the target. Inspect local instructions, CI, ownership, tracker, release gates and locks. Tailor the example plan to actual paths, a measurable outcome, positive and negative examples, checks and sensitive `strict_paths`. List existing test files only. Preview setup from the project root, review the generated files and commit authorized setup separately. Keep private records outside the checkout. Record project decisions and test commands in the existing tracker or .factory/PROJECT.md.

Run `assign` at the clean base. Include each affected document in the file list and repeat `--doc PATH` for each one. Use the [full assignment](delivery.md) for multiple criteria or dependencies. Review and freeze the generated assignment before edits. Pass the dispatch card to the builder. Run verification from a trusted checkout with the candidate as `--repo`. Run tests in isolation. Generate the first packet once, supplement it with checks, exclusions, dependencies and failure cases and freeze it before independent review. Keep the first packet for recheck. Obtain real [review receipts](review.md), check the current head again and satisfy CI and owner gates before any authorized merge.

## Upgrade or change profiles

Existing unprofiled v0.4 projects use Codex and Team conventions. Explicitly select Autonomous to retain unattended routing. An upgrade never silently overwrites installed scripts or roles. Render the new setup in a disposable copy containing mapped tests but excluding previous generated files, registry and instruction section. Use the original plan from outside that copy and specify both flags. Compare the outputs. Merge intended changes including the profiled registry, preserve customized instructions, active claims and task history, and retire only reviewed obsolete generated files. Re-preview setup, then run `check`, `eval`, `status`, the installed scripts/test_factory.py and one low-risk pilot. Keep stronger local controls and verify CI independently.
