# Does eval-builder improve evaluations?

For version 0.3.0 see the [grader and coverage trials](validation.md).

See the [follow-up trials](field-trials.md) for executable graders, limited test budgets, and timestamp precision.

Give several fresh authors the same [two fictional policies](task.md). Ask them to design a small regression suite for each. Compare what their cases actually catch with and without the [core skill](../../skills/eval-builder/SKILL.md).

## Repeat the case design experiment

1. Freeze the prompt, skill, scorer, and number of trials before starting. Alternate which group goes first. Match the model, reasoning settings, and case budgets. Give one group just the task and the other the skill text followed by the same task.
2. Use a fresh session per author. Allow only the prompt and a single JSON submission. Keep the scorer, other answers, and results out of context. Save all attempts outside the repository. Treat submissions as data.
3. After collection, run `python3 -B evals/eval-builder/score.py FILE [FILE ...]` from the repository root. Each line reports one submission. Retain invalid attempts at zero. Check labels against the policies and inspect disagreements before interpreting results.

The [scorer](score.py) changes one policy decision at a time. A test exposes a mistake when its expected result agrees with the policy and the faulty implementation gives a different answer. For instance, an example that violates two rules may still be rejected when one rule is removed. That example wouldn't detect the missing rule.

For each task, divide distinct mistakes caught by mistakes seeded. Subtract one case's share of the budget for each malformed, repeated, or mislabeled case. The minimum is zero. An over-budget suite gets zero. Average the two task scores with equal weight and multiply by 100. Report each group's mean along with raw counts.

The ferry budget allows 10 cases for 21 mistakes. The radio budget allows 12 cases for 20 mistakes. Each bad schedule can isolate at most one of 14 overly permissive rules. At least two good schedules are needed to expose all six overly strict rules. The maximum is therefore 16 of 20 on radio and 90 points overall.

## Case design pilot, skill 0.1.0

Five fresh agent sessions per group used the same model and case limits. Each author saw the task alone or the core skill text followed by the task. Authors could read the assignment and write one JSON file. They had no scoring feedback or retries. The files shared a workspace, so separation relied on instructions. A separate author designed the policies and scorer without seeing the skill or submissions.

| Group | Ferry mistakes caught across five runs | Radio mistakes caught across five runs | Mean points out of 90 |
| --- | ---: | ---: | ---: |
| Task alone | 104/105 | 80/100 | 89.52 |
| With skill | 102/105 | 80/100 | 88.57 |

The skill showed no improvement here. All ten authors reached the radio ceiling. Across 220 cases, a second calculation confirmed every expected outcome. No inputs were malformed or repeated within a suite. Both groups missed cases where long waits might override cancellation refunds.

These are repeated attempts on two synthetic tasks. The counts describe coverage of the seeded mistakes only. They do not measure production defect rates, costs, or time saved. Use fresh tasks when tuning the skill.

## Grader audit pilot, skill 0.1.0

After the case design trial hit a ceiling, we ran a separate test of a different task. We kept the skill unchanged. The [audit prompt](audit/task.md) describes a fictional freight handoff and a flawed grading process. All names and contact details in the example are fictitious. A separate author wrote the prompt and [12 checks](audit/key.md) without reading the skill.

Three new sessions got the task alone. Three got the task with the core skill and the first draft of its grading guide. The first review exposed a gap in how graders shared rulings. We revised only the [grading guide](../../skills/eval-builder/references/grading.md) to cover the overall verdict, reporting, and applying rulings to similar cases. Three more sessions repeated the task with that revision.

One answer changed after we prepared the initial review copies. We discarded the preliminary scores. Two fresh model judges independently scored all nine final answers in opposite orders, with the group labels hidden. Both judgments counted equally.

| Instructions | Judge 1 mean out of 12 | Judge 2 mean out of 12 |
| --- | ---: | ---: |
| Task alone | 12 | 11.67 |
| First draft | 10 | 10 |
| Revised guide | 12 | 12 |

The judges agreed on 107 of 108 decisions. All three revised answers explained how to carry a disputed ruling forward. The single disagreement accounts for the entire difference between the revised guide and the task alone.

This retest checks a known failure on the same example used to improve the guide. Neither trial establishes a general quality gain. Test on fresh tasks with independent human labels before drawing that conclusion.
