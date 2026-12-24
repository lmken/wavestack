# Contributing to wavestack

Thanks for adding a skill. The short version: copy the template, fill in the frontmatter, pick a category, then run `npm run validate && npm test`.

## Add a new skill

1. Copy the template into a new folder named after the skill:
   ```sh
   mkdir -p skills/my-new-skill
   cp templates/SKILL.md skills/my-new-skill/SKILL.md
   ```
   The template lives in `templates/`, outside `skills/`, so skill discovery tools such as `npx skills add` don't pick it up as a real skill.
2. Set `name` to the folder name and write the `description`.
3. Set `metadata.category` to one of the categories below.
4. Put helpers inside the skill folder and link them with relative paths. Add every reviewed file, including `SKILL.md`, by exact path to `files` in `package.json`. This list controls npm packaging and CLI installation. Keep private data, credentials and local outputs outside the repository.
5. Add the skill to the table in `README.md`.
6. Run the checks:
   ```sh
   npm run validate
   npm test
   ```
   `npm run check` runs both. `npx wavestack validate` does the same check through the CLI.

## Category taxonomy

| Category | What belongs here |
| --- | --- |
| `research` | Reading and gathering information from the web. |
| `visuals` | Making and finishing images, pixel art, ASCII art, and HDR media. |
| `frontend` | Visual effects and transitions for websites. |
| `writing` | Editing and rewriting prose so it reads clearly and naturally. |
| `security` | Checking untrusted messages and inputs before an agent reads or acts on them. |
| `career` | Preparing job applications, interviews, and offers. |
| `authoring` | Writing, auditing, and packaging reusable agent skills. |
| `engineering` | Coordinating software development, testing, review, and release. |

To add a category, add it to `CATEGORIES` in `src/skills.mjs` and document it here and in the README. The validator only accepts documented categories.

## Frontmatter rules

Every `SKILL.md` starts with YAML frontmatter that follows the [Agent Skills specification](https://agentskills.io/specification):

```yaml
---
name: my-new-skill
description: "Use this when you want to ..."
license: MIT
metadata:
  category: visuals
  version: "0.1.0"
---
```

- `name` (required): lowercase kebab-case, at most 64 characters, no leading, trailing, or doubled hyphens, and exactly the same as the folder name.
- `description` (required): non-empty, at most 1024 characters. Say what the skill does and when to use it, starting with "Use this when you want to ...", and include words an agent would match on. See [Anthropic's skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices).
- `license` (optional): `MIT` for skills in this repo.
- `metadata` (optional in the spec, required here): a map of string keys to string values. wavestack keeps `category` and `version` here, because custom top-level keys are not part of the spec.
- Keep `SKILL.md` under 500 lines and move long reference material into separate files.

## What the validator checks

`npm run validate` checks every `skills/<slug>/SKILL.md` for:

- valid frontmatter fences and parseable YAML
- `name` present, kebab-case, at most 64 characters, matching the folder name, and free of reserved words
- `description` present, non-empty, at most 1024 characters, with trigger phrasing such as "Use this when"
- `metadata.category` present and one of the documented categories
- no personal or internal strings in any file in the skill folder (local machine paths, private account names, and similar)

It also warns about non-standard top-level keys. Errors exit with code 1; warnings don't.

## Keep skills generic

Skills are public. Don't include personal names, private paths, account names, or machine-specific locations. Describe tools generically, or bundle them inside the skill folder.

CI runs `npm run validate` and `npm test` on every push and pull request.
