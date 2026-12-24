# Does a reviewer catch more defects with eval-builder?

We tested the guidance shipped as `evals` in wavestack 0.6.0 (commit `3438eb4`). The initial rename (0.2.0) kept those instructions. These trials tested what happens when we supply the skill. They did not measure whether the new name helps people or agents find it.

## Grading unseen work

We ran four pairs of fresh QA reviewer sessions on the same model. Each wrote three executable graders from a business brief. One reviewer in each pair got the brief alone. The other also got the skill and grading guide. We varied which went first, gave both the same line budget, and allowed one submission without feedback. File access was restricted by instruction. We ran the submissions in separate offline containers.

Before collecting answers, we fixed the tasks, labels, scoring, and trial count. A separate reviewer checked all 125 synthetic labels, including an exhaustive search for tied dispatch plans. Each grader had to accept legitimate alternatives and reject faulty work. We averaged the acceptance rate on good work and rejection rate on bad work, then weighted the three workflows equally. Exceptions counted as incorrect.

| Workflow | Valid and faulty examples | What made the task difficult | Brief alone | With skill |
| --- | ---: | --- | ---: | ---: |
| Conversion reports | 17 and 25 | Late corrections, clock changes, attribution, and rounding | 100% | 100% |
| Invoice settlement | 9 and 35 | Approval, retry order, duplicate actions, and unrelated balances | 100% | 100% |
| Dispatch | 13 and 26 | Dependencies, capacity, and more than one optimal plan | 100% | 100% |

Neither group missed a defect or rejected valid work. The written rules already specified what mattered. Every baseline reviewer implemented those checks without the skill. The scores left no room to measure improvement.

## Selecting a small regression suite

Eight new reviewers received operational notes and the same records with the labels removed. Each could retain six examples per workflow and had to label them. We fixed 12 migration risks per workflow in advance. A correctly labeled example could cover multiple risks. A wrong label cost one point. We calculated the maximum reachable coverage by enumerating combinations of risks within each budget.

| Workflow | Attainable checks | Mean without skill | Mean with skill |
| --- | ---: | ---: | ---: |
| Conversion reports | 8 | 8 | 8 |
| Invoice settlement | 8 | 8 | 8 |
| Dispatch | 11 | 9.25 | 9.25 |
| Total | 27 | 25.25 | 25.25 |

All 144 selections were labeled correctly. Paired reviewers chose 17, 16, 14, and 17 identical examples out of 18. They sometimes traded one risk for another. Three of four skill users covered revision ordering where the baseline favored corrections that changed the reporting date.

Every dispatch suite contained a redundant selection. Replacing a single example could cover at least one extra risk without dropping any existing coverage. The guide already suggests checking for redundancy, but that advice alone didn't prevent it. The coverage calculation had access to the hidden risk map. The reviewers did not. This measures coverage of our priorities, not observed production defects.

## Precision stress test

After seeing the perfect scores and inspecting some timestamp parsing code, we tried a separate diagnostic. We kept all eight graders unchanged and varied timestamps around four boundaries. We tried offsets of one millisecond, one microsecond, and one nanosecond before and after each boundary, plus equality. At each point we supplied both a correct and an incorrect report. These 72 probes per grader were exploratory and include repeated equality controls.

| Group | Wrong accepts | Wrong rejects | Correct verdicts |
| --- | ---: | ---: | ---: |
| Brief alone | 0 | 0 | 288/288 |
| With skill | 8 | 8 | 272/288 |

Two skill-assisted graders lost precision beyond six fractional digits. A payment one nanosecond after a visit looked simultaneous, so the graders accepted a report with no conversion and rejected the correct one. The other failures involved the 24-hour limit, the record ingestion cutoff, and the event occurrence cutoff.

In separate copies we changed only how the two graders represented and compared timestamps. Keeping the fractional digits separately fixed all 16 wrong decisions. Both copies passed all 125 original examples and all 72 probes. This isolates the implementation defect. Four reviewers per group and a diagnostic chosen after inspection cannot establish that the skill caused it.

## Interpretation

We found no measurable advantage here. The brief supplied detailed acceptance rules, paired reviewers made similar selections, and the skill's advice to check boundaries left a practical question unanswered. Can the grader distinguish the closest two values the source system can represent?

For the next independent trial, compare the current guide with a short instruction to check the smallest meaningful difference through the entire grading path and to try one case swap before finalizing a suite. Use new domains and hide the risk mapping. Do not reuse these examples as unseen evidence.

These are synthetic workflows on one model. The sessions were independent attempts, not independent samples of customers or production incidents. We did not measure human review cost, token usage, or adoption.
