# wavestack

A categorized collection of [Agent Skills](https://agentskills.io/specification) for AI agents, with a zero-dependency CLI to list, read, install, and validate them.

Skills live in `skills/<name>/SKILL.md`, so standard skill loaders and `npx skills add` discover them automatically.

## Skills

Jump to: [Research](#research) · [Visuals](#visuals) · [Frontend](#frontend) · [Writing](#writing) · [Security](#security) · [Career](#career) · [Authoring](#authoring)

Or browse live from the CLI with `npx wavestack list` (or `--category <cat>` / `--json`).

### Research
*Reading and gathering information from the web.*

- [`xtxtify`](skills/xtxtify/SKILL.md) — Read public X posts or URLs as plain text or JSON via `x.txt.mn`, no X API required.

### Visuals
*Making and finishing images, pixel art, ASCII art, and HDR media.*

- [`asciify`](skills/asciify/SKILL.md) — Turn an existing photo, painting, or video into colored, edge-aware ASCII art (PNG or looping MP4).
- [`hdr-video-glow`](skills/hdr-video-glow/SKILL.md) — Make SDR videos or stills glow above UI white on iPhones and X (HLG HDR video, Ultra HDR JPEG, or PQ HEIC).
- [`pixel-art-craft`](skills/pixel-art-craft/SKILL.md) — Make, clean up, or animate true grid-aligned pixel art that survives upscaling and social compression.

### Frontend
*Visual effects and transitions for websites.*

- [`distortion-waves`](skills/distortion-waves/SKILL.md) — Add a WebGL distortion-wave view transition anchored to the triggering button, pill, or card.
- [`liquid-glass-refraction`](skills/liquid-glass-refraction/SKILL.md) — Build real optical liquid-glass cards and pills with SVG rim refraction on Chromium and WebGL fallback on iOS, Safari, and Firefox.

### Writing
*Editing and rewriting prose so it reads clearly and naturally.*

- [`humanize`](skills/humanize/SKILL.md) — Rewrite AI-sounding prose into direct, natural human writing without changing facts.

### Security
*Checking untrusted messages and inputs before an agent reads or acts on them.*

- [`inbox-injection-screening`](skills/inbox-injection-screening/SKILL.md) — Screen inbound emails, DMs, or pasted messages for hidden prompt injection and output a safe visible-only copy.

### Career
*Preparing job applications, interviews, and offers.*

- [`job-application-playbook`](skills/job-application-playbook/SKILL.md) — Run a full job application workflow: company brief, tailored resume, hiring-team outreach, tracker update, and interview prep.

### Authoring
*Writing, auditing, and packaging reusable agent skills.*

- [`waveskill`](skills/waveskill/SKILL.md) — Write, audit, sanitize, and package portable agent skills to wavestack's standard.

## Install skills into a project

With the wavestack CLI (copies skills into `./.agents/skills` by default):

```sh
npx wavestack list                  # see every skill, grouped by category
npx wavestack install xtxtify       # install one skill
npx wavestack install --all         # install all of them
npx wavestack install --all --dir .claude/skills
```

Or with the [skills](https://www.npmjs.com/package/skills) CLI, straight from GitHub:

```sh
npx skills add lmken/wavestack
```

Requires Node.js 18 or newer.

## CLI usage

```
wavestack list [--category <cat>] [--json]
wavestack show <skill> [--json]
wavestack install <skill|--all> [--category <cat>] [--dir <path>] [--dry-run] [--force] [--json]
wavestack validate [--json]
wavestack --help | --version
```

Examples:

```sh
npx wavestack list --category visuals
npx wavestack list --json
npx wavestack show pixel-art-craft
npx wavestack install hdr-video-glow --dry-run     # preview, writes nothing
npx wavestack install asciify --force              # overwrite an existing copy
```

`install` never overwrites a skill folder that already exists unless you pass `--force`, and it checks every conflict before writing anything. Every command supports `--help`, and errors say what to run instead.

## Standards

Every skill in wavestack follows [`waveskill`](skills/waveskill/SKILL.md) — our standard combining the [Agent Skills specification](https://agentskills.io/specification), Anthropic's skill-authoring best practices, frontmatter and trigger discipline, portability/leak checks, and automated validation (`npm run check`).

## License

[MIT](LICENSE)
