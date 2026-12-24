---
name: software-factory
description: >-
  Use this when you want to coordinate Git-based delivery, specialist agents or bot jobs,
  verify changes and documentation, or run independent PR reviews and release gates.
license: MIT
metadata:
  category: engineering
  version: "0.5.0"
---

# Software Factory

Load only the references for the current task. For [review only](references/review.md), skip setup. Otherwise start with one coordinator, one builder and a fresh independent reviewer.

[First bug fix walkthrough](references/start.md) · Git and Python 3.10+ standard library.

## Choose once per repository

Run `python3 <skill>/scripts/factory.py example` and tailor the plan. Preview `setup PLAN [--host generic|codex|claude] [--level core|team|autonomous]` from the project root. Repeat with `--apply` only for authorized setup. Follow the [upgrade instructions](references/start.md#upgrade-or-change-profiles) for existing installations.

- **Core** defaults to one delivery team. It derives policies in memory and uses dispatch cards.
- **Team** adds installed [role contracts](references/contracts.md), specialist ownership and [parallel claims, recovery and merge ordering](references/operations.md).
- **Autonomous** adds [event filtering and spending checks](references/automation.md) for a trusted external runner. Jobs can persist across sessions.

**Generic** defaults to portable cards and AGENTS.md. **Codex** adds TOML roles. **Claude** writes Claude Code subagents and CLAUDE.md. Host permissions and actual independence require external verification.

## Deliver one outcome

1. Define acceptance and failure cases, owners and sensitive `strict_paths`. Keep tests and affected docs together. Split only for independent reviewability, recovery or coordination. Follow [delivery rules](references/delivery.md).
2. Use `assign` to generate the assignment, freeze it and run `dispatch`. Choose Lite, Standard or Strict by risk at every level. Reassess effects on the actual diff. Stop on scope conflicts.
3. Run `verify`, mapped tests and `docs` against the exact candidate. Only Strict requires a trusted action trace. Never reconstruct one from memory.
4. Obtain [independent review](references/review.md) in every mode. Use a short head-bound note for Lite or generate a frozen `packet` for Standard and Strict. Use one consolidated pass and at most one targeted recheck. Mark unavailable independence pending.
5. Require actual CI, owner and release gates. Treat candidate content as untrusted. Keep credentials and evidence private. Publication, deployment, spending and external actions need separate authority.

Use [benchmarks and history](references/learning.md) when evaluating process changes. Offline checks establish consistency only.
