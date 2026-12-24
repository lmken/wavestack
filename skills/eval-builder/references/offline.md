# Score saved outputs offline

Run [evals.py](../scripts/evals.py) from the skill folder with Python 3.10+. It reads JSON Lines, prints JSON, and makes no writes or model calls. Keep real data outside the skill. Send only inputs and necessary context to the candidate.

```sh
python3 scripts/evals.py validate templates/cases.jsonl
python3 scripts/evals.py run templates/cases.jsonl templates/candidate.jsonl
python3 scripts/evals.py compare templates/cases.jsonl templates/baseline.jsonl templates/candidate.jsonl
```

The [candidate](../templates/candidate.jsonl) passes all three [cases](../templates/cases.jsonl). It fixes one [baseline](../templates/baseline.jsonl) failure. The baseline sent a draft without consent.

## Files

Each file needs one object per ID, in any order. Use nonsensitive IDs and fault names containing ASCII letters, digits, dots, hyphens, or underscores.

- **Cases:** Supply `id`, `input`, optional boolean `critical`, and either an `accept` array of exact alternatives or a `rubric` string.
- **Observations:** Supply `id` and `output`. For rubrics, replace output with boolean `passed` and nonempty `evidence` from trusted review. The tool records that verdict without verifying it.
- **Errors:** A row like `{"id":"route","error":"timeout"}` counts as a failure. Use separate files per repeat.

JSON numbers compare by exact decimal value. `1` equals `1.0` but differs from `true`. Array order and string whitespace matter. Object key order doesn't. Verify syntax, units, and precision before conversion.

## Challenge exact graders

Run `python3 scripts/evals.py audit cases.jsonl controls.jsonl` on exact cases only. Supply independently labeled outputs for each case. For a case accepting either "hold" or "defer", try

```json
{"id":"pending","valid":["hold","defer"],"faults":{"early-release":"ship"}}
```

Include a distinct valid alternative for multiple accepted answers. Reuse fault IDs across cases for the same mistake. Try a near miss one source unit away. Inspect caught and escaped faults and rejected valid examples (numbered from 1).

Mark spare controls `"reserve":true`. Use `"groups":["weekend","manual"]` for situations to retain. The best single swap must add defect coverage, preserve every represented group and catch, and keep critical cases. Failed controls block suggestions. Swap the flags and rerun. Check unseen mistakes separately.

Invalid data exits 2. Failed runs or audits exit 1. Comparisons exit 1 on losses, candidate errors, or candidate critical failures. Otherwise expect 0. Check persistent failures and baseline errors before claiming improvement.
