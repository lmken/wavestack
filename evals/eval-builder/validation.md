# Eval Builder 0.3.0 trials

**The offline helper improved coverage of known mistakes. The shorter instructions alone showed no advantage on these tasks.** Test a suggested exchange on unseen examples before adopting it.

## Grading and test selection

We asked fresh QA reviewers to write executable graders for printing quotes and streaming chapter boundaries. They also selected five regression cases each for two publishing teams, using simulated historical fault records. We froze 130 labels before collecting submissions. An independent check confirmed the labels and enumerated the best selections.

In each of three rounds, one reviewer got the task alone, one also got the 0.2.0 guide, and one got the draft 0.3.0 guide. We rotated the order, used the same model, and took one submission per reviewer without feedback. After adding group protection, three fresh reviewers repeated the tasks with the final guide. Reviewers could test their own work. File separation relied on instructions. We ran submitted graders in separate offline containers. Exceptions counted as errors. We measured valid accepts and faulty rejects separately.

All 12 reviewers passed every check. Each accepted 44 valid outputs, rejected 86 faulty ones, and covered the maximum of 20 and 23 historical faults. The baseline left no room for improvement. These reviewers could compute an exact optimum. The optional helper below serves a different need, checking an existing suite with a single exchange.

## One exchange at a fixed budget

We separately ran the helper on all 2,730 possible five-case starting suites across both teams, keeping one case mandatory per team. For each, we checked the suggestion against an exhaustive search of eligible single exchanges and replayed the resulting controls.

- 2,442 suites gained coverage. The rest stayed level. None lost a previously caught defect.
- Mean known defects covered rose from 17.22 to 19.52. These starting configurations overlap heavily. They are not independent production trials.

## Do gains transfer?

A separate reviewer wrote faulty versions of each policy without seeing the calibration faults. We excluded any new fault affecting exactly the same cases as a calibration fault. We counted distinct remaining defects caught before and after the suggested exchange. Unchanged suites count as ties.

| Policy | Starting suites | New defects | Mean caught before | Mean caught after | Better, same, worse |
| --- | ---: | ---: | ---: | ---: | ---: |
| Support routing | 286 | 3 | 0.88 | 0.45 | 0, 203, 83 |
| Storage billing | 286 | 5 | 2.73 | 2.99 | 76, 183, 27 |

Including all eight faults per policy, even those matching known patterns, made both policies look better. Mean coverage rose from 2.58 to 3.52 for routing and from 3.61 to 4.45 for billing. That broader measure hid the routing regression.

The routing regression prompted a change. An exchange may preserve every known catch yet drop the last example of a situation. Users can now protect groups such as region or outcome.

We froze a new returns policy with 18 cases and tested every six-case starting suite containing one mandatory case. We protected all represented outcomes, regions, purchase channels, and receipt, gift, opened, and fault statuses. The independent reviewer supplied 12 mistakes. Nine had new failure patterns.

| Returns suites | Known faults out of 8 | New faults out of 9 | Improved | Tied | Regressed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Starting suites | 5.45 | 4.84 | | | |
| Exchange without groups | 6.91 | 5.46 | 2,713 | 2,418 | 1,057 |
| Exchange preserving groups | 6.89 | 5.48 | 2,762 | 2,445 | 981 |

The last three columns count changes in new faults caught against the 6,188 starting suites. Including all 12 independently written faults, the mean rose from 6.32 to 7.70 with either exchange. Coverage fell in 52 suites without protection and 44 with it.

Group protection reduced regressions slightly. It did not eliminate them. These are synthetic tasks with small fault banks. The helper proposes changes and never writes them.

## Token use

The core guide shrank from 832 to 610 tokens (27%). The optional offline reference grew by 75 tokens. Reading both still costs 147 fewer tokens than before.

| Instructions | Request tokens | Mean submission tokens |
| --- | ---: | ---: |
| Task alone | 831 | 539 |
| 0.2.0 | 1,672 | 539 |
| Draft 0.3.0 | 1,446 | 535 |
| Final 0.3.0 | 1,450 | 540 |

We counted the supplied request and submitted Python file with `o200k_base`. These counts exclude reasoning, tool use, and any work to prepare controls. Total cost savings are unknown.
