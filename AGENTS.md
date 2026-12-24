# AGENTS.md

Instructions for agents working on `wavestack`.

## Writing and docs

Before committing or pushing any prose changes to this repo (`README.md`, docs, skill descriptions, or `SKILL.md` copy), run the repo's own `humanize` skill (`skills/humanize/SKILL.md`) over everything you wrote or edited.

- Keep prose direct, concrete, and natural.
- Do not use em dashes.
- Keep `wavestack` lowercase.
- Keep inline colons after short item headers in bulleted lists (for example, `- skill: description`).

## Skills and verification

- New or edited skills must follow `skills/waveskill/SKILL.md`.
- Run `npm run check` (`npm run validate && npm test`) and make sure it passes before pushing.
