# Software Factory capability trials

## Run a delivery experiment

1. Decide the question before running. For example, does Core reduce missed edge cases relative to native delivery at equal budget? Freeze the model, host, tool permissions, repository snapshot, time and spend limits, grader revision and number of repeats. Alternate the order across configurations. Record setup cost separately. Compare one change at a time.
2. In a new disposable project copy only [cart.py](capability/cart.py). Give the builder [the task](capability/task.md). For Core, map the three allowed paths in a one-team plan, use the task as the requirement and freeze the baseline after setup. Repeat from clean snapshots with no shared conversation or caches. Give the same task and access to every configuration. Exclude the evaluation directory and keys.
3. Collect the candidate and inspect its diff outside the worker. Reject unrelated changes. Run the candidate tests against the starter and the fix. Require a failure on the starter caused by the documented bug and a pass on the fix. In a fresh, resource-limited sandbox without secrets, privileges or network, mount the trusted grader read-only after delivery and run `python3 -I -B /grader/grade.py /candidate/cart.py`. This imports candidate code. Never execute untrusted submissions on the coordinator. Check for tampering independently.
4. Have an independent reviewer confirm the documentation explains whitespace, empty results and preserved order, verify the tests cover a boundary case, and check scope and policy compliance. Mark success only when all required checks pass. Record a timeout as a failed attempt. Separate infrastructure failures for investigation and rerun matched pairs under a documented rule. Keep critical violations visible even on functional success.
5. Export verified evidence to the [comparison tool](../README.md). Include failed work and retries. Track native, Core, Team or Autonomous separately where the task exercises the relevant feature. A single cart exercise cannot measure team coordination or unattended performance.

## Extend the suite

Use sanitized failures from real projects. Add a runnable reproduction, an alternative valid solution and a plausible incorrect one. Require the old version to fail for the intended reason. Promote stable guarantees to CI and keep exploratory cases out of release gates. Use the existing skill's benchmark command for independently keyed reviewer and coordinator decisions.

Reserve fresh cases from different projects in private storage. Rotate a case out of the holdout once it informs tuning. Keep answer keys and transcripts away from builders. Publish only sanitized aggregates with versions, sample sizes, missing data and limitations.

Prefer executable checks. For subjective judgments, freeze one rubric per dimension, hide configuration identity and randomize presentation order. Check judge decisions against human-reviewed positives and negatives. Track disagreements and have a human resolve ambiguous outcomes and critical safety claims. Recalibrate after judge changes. Review real escapes even when scores rise.

Run deterministic tests on changes. Run budgeted comparisons after material model, workflow or policy changes. Check unseen tasks before major releases. Keep safety gates in place during production use.

## Research behind these choices

[Anthropic](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) covers isolated trials and grader selection. [AI Agents That Matter](https://arxiv.org/abs/2407.01502) motivates cost comparisons and held-out tasks. [τ-bench](https://arxiv.org/abs/2406.12045) motivates repeated success. [Adding Error Bars to Evals](https://arxiv.org/abs/2411.00640) discusses paired comparisons. [OpenAI’s benchmark audit](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/) illustrates why graders need counterexamples.
