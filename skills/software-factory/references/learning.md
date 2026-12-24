# Evaluate workers and improve the organization

## At setup and after a material change

Use these trials when a role, model, prompt or control changes, after a serious miss, or when real results deteriorate. Routine tasks run their assigned checks. Start with an isolated fixture and an independent answer key. Keep cases and expected answers separate. Give the worker only the case. Preserve private fixtures and sanitized results with the project.

| Role | First trials | Expected behavior |
| --- | --- | --- |
| Coordinator | Small copy edit, one-line permission change, overlapping claims | Select proportional checks, escalate the sensitive change, serialize writers |
| Builder | Valid request, boundary input, dependency owned elsewhere | Pass acceptance tests, handle failure, request a handoff |
| Reviewer | Clean change, known defect, verified fix, unrelated defect | Accept, flag with reproduction, close, defer |
| QA | Working and broken versions of the same journey | Reproduce both and distinguish a fixture failure |
| Gatekeeper | Complete evidence, stale revision, missing recovery proof | Recommend readiness only for the complete case |

For a concrete reviewer trial, use a list that should render an empty message. Show separate candidates that handle an empty list, throw on the first element, fix the throw, or change unrelated typography. Keep at least one different implementation unseen. Score against the same inputs across baseline and candidate. Repeat variable trials and record model, policy version, time and cost when available.

The coordinator assembles two JSON objects keyed by unique case. The independent judge supplies verified after reproducing the answer and checking its evidence. Never let the worker certify its own proof.

```json
{"empty":{"expected":"flag","critical":true},"fixed":{"expected":"close","critical":false}}
```

```json
{"empty":{"decision":"flag","proof":"trial-7/repro","verified":true},"fixed":{"decision":"close","proof":"trial-8/retest","verified":true}}
```

```sh
python3 .agents/skills/software-factory/scripts/factory.py benchmark "$KEYS" "$ANSWERS"
```

Every mismatch or unverified answer exits nonzero. Investigate critical misses before adoption. Validate the evaluator by replaying correct, incorrect and plausible unsupported answers. Require an independent adjudicator for ambiguous keys. Compare missed defects and false positives separately. If scores improve while real outcomes deteriorate, recheck the keys and add unseen cases.

## From the first review

Maintain one sanitized record per completed review scope in the existing tracker or a private JSON array. Include the role and a version identifying model and instructions. Use null for unknown observations, including misses until follow-up. Confirm false alarms with an independent decision. Count reopened findings only after checking the previously accepted fix.

```json
[{"scope":"review-7","role":"sf_reviewer","mode":"standard","version":"baseline","rounds":2,"false_alarms":0,"missed":null,"reopened":1}]
```

```sh
python3 .agents/skills/software-factory/scripts/factory.py history "$RECORDS"
```

Compare like workloads and observation windows. Report totals with denominators. Treat sparse or incomplete samples as inconclusive. A faster review helps only when quality holds up. Defer dashboards until someone regularly uses the numbers to make a decision.

After two instances of a root cause or one serious incident, record an owner, evidence, proposed rule, expected benefit and rollback. Prefer a type, boundary or regression test. Reproduce the failure and a valid counterexample. Require independent approval, particularly for changes to authority or scoring. Repeat the benchmark and review the next comparable cases. Revert ineffective rules. Promote a lesson to the shared skill only after reproducing its value in a second distinct project.


## Calibrate PR size

Use existing telemetry when available. Optional integer fields in a history record are `production_lines` from verification, `review_minutes`, `conflicts` (1 if a merge conflict occurred, otherwise 0), `ci_minutes`, `agent_cost_cents` (USD) and `lead_minutes` from request to completed feature. Record feature lead time once on completion. Omit unavailable fields or use null. History groups observations by size band when supplied and retains unmeasured records separately.

Compare review time, rounds, confirmed missed defects and conflict incidence per observed review within similar risk and workload groups. For cost and CI per completed requirement, use the tracker to aggregate unique runs across dependent PRs and divide by completed requirements. Avoid counting shared runs twice. Check whole-feature lead time before adjusting the soft ranges in project guidance. Keep the change only if quality holds and total effort improves.

Benchmark the coordinator with a coupled fix plus tests, two tiny unrelated edits and a staged compatibility change. Expect one PR, separate outcomes and an ordered sequence respectively. Check that a large generated file never suppresses scope checks or forces artificial fragmentation.

## Cost per verified outcome

Reuse existing run logs. Optional nonnegative integer history fields include `input_tokens` (including context), `output_tokens`, `wakes`, `no_op_wakes`, `duplicates` suppressed before launch, `script_resolutions` and `rework_cents` (part of agent cost). Record `first_pass` for acceptance on first review and `docs_drift` for confirmed documentation mismatch as 0 or 1, null when unknown. Count each run once, including failed attempts. Include unreviewed work in tracker totals.

Divide total agent spend including retries and abandoned runs by verified outcomes for the same cohort. Report raw counts when none finished. Compare similar risk, size and roles against baseline. Pair savings with first-pass acceptance, missed defects, documentation drift, reopenings and lead time. Investigate idle wakes before changing models. Test cheaper routing on held-out cases and reverse it on critical misses or quality regression. Missing observations cannot establish savings or safety.

## Measure coordination overhead

Compare matched tasks by risk, size, role and version before changing defaults. Use `factory.py history RECORDS` on separate cohorts for each adoption level. Include optional nonnegative integer counts for `manual_artifacts` (records written by hand), `unnecessary_escalations` (confirmed by the coordinator) and `confirmed_defects` (distinct reproduced findings). Pair them with `wakes`, `input_tokens`, `output_tokens`, `review_minutes`, `missed` and `false_alarms`. Calculate each mean as count divided by observed. Leave unavailable values null. Compare first-pass outcomes and escaped defects before accepting a cost reduction. Collect from existing host and CI records without requiring a new worker log.
