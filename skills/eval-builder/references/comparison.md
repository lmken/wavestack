# Comparing two versions

Before collecting results, define the minimum improvement worth its cost, which regressions would block adoption, and when to stop collecting data. Use the owner's tolerance for errors. A threshold chosen after seeing the scores needs a fresh test.

## Pair the work

- Sample real tasks across relevant groups. Split related examples by customer, document, or task family before tuning. Keep challenge cases separate from estimates of everyday performance.
- Freeze inputs, grader, model settings, available tools, and resource limits except for the change under test. Start each attempt clean. Alternate or randomize order and conceal version labels from judges.
- Schedule the same number of attempts per case in advance. Preserve the schedule alongside versions and evidence. Record each attempt, including failures. Distinguish a model timeout from a broken test environment. Investigate missing records before comparing.
- For agent tasks, reset external state between attempts and verify the final state independently. Include tool calls, retries, and human intervention in the budget.

## Read the differences

Count paired wins, losses, and ties. If both versions pass 8 of 10 cases but one fixes two wording errors and introduces two privacy failures, the totals hide the decision.

For repeated trials, report first-attempt success, success at least once, and success every time per task. Use the measure that matches the real retry policy. Ten reruns of one task tell you about consistency on that task.

For a representative sample, estimate uncertainty by resampling independent task groups with replacement, keeping both versions and all repeats together. Recompute the mean paired difference for each sample and report the interval and assumptions. With few groups, selected examples, or no variation, show counts and disagreements instead of claiming precision. Collect more independent tasks if plausible effects would change the decision.

Divide **all** measured cost, including failed attempts, by verified successes. With no successes the ratio is undefined. Track elapsed time, tokens, retries, and review time when relevant. Keep missing measurements explicit. If a similar result costs much less, the cheaper approach may win.
