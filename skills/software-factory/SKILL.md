---
name: software-factory
description: >-
  Use this when you want to set up or run Git-based software delivery for one developer, coordinated
  specialist agents or persistent bot jobs. Use for risk-based dispatch, change
  verification, paired documentation, finite independent PR review and release gates.
license: MIT
metadata:
  category: engineering
  version: "0.5.0"
---

# Software Factory

Start with one coordinator, one builder and a fresh independent reviewer. For a review request alone, follow [independent review](references/review.md) without installing anything.

**[Run a complete bug fix](references/start.md)** from a failing test to a local merge in a disposable repository. Requires Git and Python 3.10+ with the standard library.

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

Use [benchmarks and history](references/learning.md) to compare quality, cost and coordination overhead. Offline checks establish consistency only.
