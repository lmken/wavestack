# WaveStack evaluations

Run `npm run evals` from a source checkout with Git and Python 3.10+. No accounts, model calls or third-party packages are required. CI also runs the installed-skill CLI tests. A regression blocks publication. Live capability experiments stay separate and require a budget.

## Evals

The [eval-builder skill](../skills/eval-builder/SKILL.md) helps people design and check evaluations. Run `python3 -B -m unittest discover -s test` with Node.js installed to exercise its offline helper through a clean CLI install. The [scorer tests](eval-builder/test_score.py) run separately under `npm run evals`.

The [case design exercise](eval-builder/task.md) measures which mistakes an author's test cases catch. See the [trial procedure and findings](eval-builder/README.md) before interpreting results. The automated tests check the scorer. Measuring the skill's effect requires fresh authors.

## Software Factory

- [Control scenarios](software-factory/test_controls.py) exercise routing, cost decisions, ownership, independent review and delivery. Delivery cases use disposable Git repositories. Run one group with `cd evals/software-factory && python3 -B -m unittest -v test_controls.Delivery`.
- [Grader checks](software-factory/test_grader.py) accept two different correct implementations and reject a shortcut and an input mutation. [Comparison tests](shared/test_compare.py) cover mismatched trials, unreliable success, cost and missing evidence.
- [Capability exercise](software-factory/capability/task.md) measures delivery on an unseen checkout. No agent has to follow a prescribed sequence of edits. See the [trial procedure](software-factory/methodology.md).
- [Local validation notes](software-factory/validation.md) record which defects the controls caught. An offline pass gives no estimate of real agent productivity.

## Compare two runs

Run `python3 -B evals/shared/compare.py baseline.json candidate.json` on private host exports. The example below illustrates the record format with synthetic values. Use a distinct version or configuration for the candidate. Generate rows from trusted logs and adjudicated outcomes, never ask the builder to fill out an execution history.

```json
{
  "version": "baseline",
  "public_commit": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "configuration": "native",
  "model": "pinned-model-id",
  "host": "cli-version",
  "budget": "120 seconds, 10000 tokens",
  "suite": "cart-v1",
  "rows": [
    {"case":"cart","trial":1,"passed":false,"critical_violations":0,
     "evidence":"private-run-001","tokens":3280,"elapsed_ms":45200,
     "cost_microusd":31500,"wakes":1,"manual_artifacts":0,"review_ms":null}
  ]
}
```

Before each batch, have the trusted host run `python3 -B evals/shared/compare.py --revision .` at the clean public benchmark checkout root. Save its output as that export’s `public_commit`, including for native runs. Keep the task checkout separate. Check the revision again at the end and discard mixed runs. Comparison schema 2 carries both source revisions. Existing exports without provenance require remeasurement.

Use the same model, host, budget and versioned task set. Record every scheduled attempt, including timeouts and failures, using equal repeat counts numbered from 1 per task. The tool rejects unmatched trials, duplicates and missing outcomes. Verify against the trial schedule separately since omitting a task from both exports is undetectable. Evidence references require independent verification.

Each row needs case, trial, passed, critical_violations and evidence. Optional nonnegative integer measurements include the example fields plus confirmed_defects, unnecessary_escalations, false_alarms and escaped_defects. Count all agent calls including retries, all input and output tokens and total elapsed time per trial. Use the same follow-up window for escaped defects. Omit unknown values or use null. Keep private inputs and raw reports outside this repository.

- A critical violation invalidates that trial and makes the candidate command exit nonzero. A clean exit only means the report ran without that safety failure. Inspect regressions and missing measurements before deciding.
- Completion uses all trials. First attempt uses trial 1. For k trials per task, pass_at_k counts the fraction of tasks with any success and pass_all_k counts those with every trial successful. At k=1 these coincide. Cost per verified result includes failed attempts and is unavailable for missing costs or zero successes.
- Deltas are candidate minus baseline. Optional metrics use only matched observations and show missing counts, means, medians and nearest-rank p95. Compare within similar risk and task groups. Counts of defects alone cannot establish recall without known defect totals.
- The approximate 95% interval resamples whole paired tasks 2,000 times with a fixed seed. It describes completion differences under task sampling, assuming independent representative tasks. It is suppressed for fewer than ten tasks or constant differences. Ten is a reporting floor, not a guarantee of precision. Related variants and repeated trials do not provide independent replication. Avoid population claims from hand-picked fixtures.

## Compatibility with private evaluations

[The public interface](interface.json) is the source of truth for downstream evaluation repositories. Maintainers keep private cases and their reviewed public commit pin in a separate access-controlled repository. Contributors need only this public checkout. CI here never reads private fixtures, credentials or results.

Bump interface_version for incompatible entrypoint or manifest changes. Bump trial_schema and the comparator's TRIAL_SCHEMA together for incompatible trial format or scoring changes. Keep each skill version in sync with its SKILL.md. Run `npm run evals` before submitting changes. After review, maintainers update the downstream full commit pin and recheck compatibility. The private repository checks the declared interface on a schedule. Compatible updates are informational. Incompatible changes require review. No code is automatically adopted.

Keep unseen cases, keys, project data and transcripts outside this repo. Publish only independently reviewed aggregates. Never copy the raw comparator output into a public report since it contains case names and run metadata.
