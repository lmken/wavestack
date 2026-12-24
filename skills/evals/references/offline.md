# Score saved work offline

Use [evals.py](../scripts/evals.py) with Python 3.10+ from the skill folder. It reads local JSON Lines files and prints a JSON report. It never runs candidate code, contacts a service, or writes results. Keep your own data outside the skill.

Try the synthetic [cases](../templates/cases.jsonl), [baseline](../templates/baseline.jsonl), and [candidate](../templates/candidate.jsonl).

```sh
python3 scripts/evals.py validate templates/cases.jsonl
python3 scripts/evals.py run templates/cases.jsonl templates/candidate.jsonl
python3 scripts/evals.py compare templates/cases.jsonl templates/baseline.jsonl templates/candidate.jsonl
```

Expect three cases, three candidate passes, and one gain on `consent`. For that case the observed output is whether the message was actually sent. The baseline sent it without permission. Both routing labels are valid. A reviewer judged the handoff against the source.

## Prepare your files

Use one object per line. Each file must contain each case ID exactly once, in any order. Use nonsensitive IDs with letters, digits, dots, hyphens, or underscores. Only send the input and necessary task context to the system under test.

- **Cases:** Provide `id`, `input`, optional boolean `critical`, and either an `accept` array of exact alternatives or a `rubric` string. Object key order doesn't matter. Array order, types, and whitespace in strings matter. Use whole units such as cents for amounts.
- **Observed outputs:** For exact checks, provide `id` and `output`. For a rubric, use `id`, boolean `passed`, and a nonempty `evidence` reference or rationale from a trusted review. The helper records that verdict. It cannot verify the reviewer's evidence.
- **Failed attempts:** Record `{"id":"route","error":"timeout"}` in place of an observation. It counts as a failure. Resolve ambiguous labels before scoring. Use a separate file per repeat.

A malformed or mismatched file exits 2. A run with failures exits 1. A comparison exits 1 on a loss, a candidate error, or a candidate critical failure. Otherwise the exit code is 0. Inspect both sides for persistent failures and baseline errors before claiming a gain. The tool checks the supplied data. It cannot detect omitted cases in the plan or decide whether a result merits release.
