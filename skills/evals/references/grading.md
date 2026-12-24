# Choosing and checking a grader

Choose the cheapest evidence that would convince a skeptical reviewer. Combine checks when different claims need different evidence.

| Claim | Check | Counterexample to try |
| --- | --- | --- |
| A calculation is correct | Recompute from the source using the specified units and rounding | Right number in the wrong currency |
| A report is grounded | Match each material claim to the cited passage and check what it actually supports | A real citation that contradicts the claim |
| A rewrite helps the reader | Blind review against a concrete audience and task | Polished copy that drops a deadline |
| An agent completed a request | Inspect the resulting state and forbidden side effects | A confirmation message with no change, or a duplicate action |

Grade the path only when the path matters, such as required consent before a change. Use trusted logs for that check. A correct final state can hide an unauthorized action that was later reversed.

## Write a rubric people can apply

Score one property at a time. Define what passes, what fails, and when evidence is insufficient. Explain how those checks determine the overall verdict. A preference must never offset a mandatory failure. Show how to count passes, failures, and unresolved cases in the report.

For a handoff note, suppose the source says “The editor will approve the draft by Friday.”

- **Pass:** “Draft approval is due from the editor by Friday.” The actor, action, and deadline agree.
- **Fail:** “The editor approved the draft Friday.” It invents completion.
- **Review:** The source names two conflicting deadlines. Resolve the conflict before scoring.

## Check agreement

1. Collect correct alternatives, near misses, obvious failures, and attempts to fool the grader. Include a pair that differs in only one important fact. Have a qualified reviewer label them without seeing the grader's decisions.
2. Hide the author and version. For a model judge, separate instructions from quoted material, require evidence for each verdict, and reverse the order of paired answers to check position bias. Test whether extra length or instructions in the answer sway the verdict.
3. Count wrong accepts out of known bad examples and wrong rejects out of known good ones. Report unresolved cases separately. For example, a judge that accepts everything scores 95% on 95 good and 5 bad answers while missing all 5 defects.
4. Resolve disagreements against the source before reporting. Record the ruling in a shared example, brief all graders, and recheck similar cases. Escalate unresolved high-impact decisions to a human.
5. Retest on fresh labeled examples. Without independent labels, report the limits of the check.

When space is tight, keep the diagnosis short. Leave enough room for someone else to apply the rules and reproduce the final count.
