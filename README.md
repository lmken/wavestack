# wavestack

A small, categorized collection of [Agent Skills](https://agentskills.io/specification) for AI agents, with a zero-dependency CLI to list, read, install, and validate them.

Skills live in `skills/<name>/SKILL.md`, so standard skill loaders and `npx skills add` discover them automatically.

## Skills

| Category | Skill | Description |
| --- | --- | --- |
| research | [`xtxtify`](skills/xtxtify/SKILL.md) | Use this when you want to read a public X (Twitter) post or URL as plain text or JSON without the X API or an X connector, via x.txt.mn. |
| visuals | [`asciify`](skills/asciify/SKILL.md) | Use this when you want to turn an existing photo, painting, or video into an ASCII-art look (colored glyphs, edge-aware characters, optional seamless loop) as a PNG or MP4, not when you want a still animated into a new video. |
| visuals | [`hdr-video-glow`](skills/hdr-video-glow/SKILL.md) | Use this when you want an ordinary (SDR) video or still image, such as art or a profile picture, to glow brighter than the app UI on iPhones and X, as HLG HDR video or an Ultra HDR gain-map JPEG / PQ HEIC for images. |
| visuals | [`pixel-art-craft`](skills/pixel-art-craft/SKILL.md) | Use this when you want to make, clean up, or animate pixel art (stills or looping videos), including turning an AI-generated image into true pixel art, so every frame sits on one clean pixel grid and survives upscaling and social-media compression. |
| frontend | [`distortion-waves`](skills/distortion-waves/SKILL.md) | Use this when you want a website to use the libraries.dev Distortion Waves transition, a colorful WebGL wave that carries one view into another from the button that started it, especially on small or glassy elements like a pill, button, or card. |
| frontend | [`liquid-glass-refraction`](skills/liquid-glass-refraction/SKILL.md) | Use this when you want a website to have real liquid-glass cards or pills: frosted glass whose rim bends what is behind it (background, text, other cards), in Chromium and with a fallback for Safari, iOS, and Firefox. |
| writing | [`humanize`](skills/humanize/SKILL.md) | Use this when you want to rewrite AI-sounding prose into direct, natural, human writing without changing facts, across essays, posts, replies, emails, technical docs, notes, plans, decks, or copy. Also catches slogan headings and pitch-deck register. |
| security | [`inbox-injection-screening`](skills/inbox-injection-screening/SKILL.md) | Use this when you want to check an inbound message before you or any agent reads or acts on it, such as an inbound email or pasted outside message (a raw .eml file, an HTML email body, a forwarded reply, a newsletter reply, a form submission, or a DM). Screens it for hidden prompt injection aimed at AI assistants and returns a verdict plus a safe visible-only plain-text copy. |
| career | [`job-application-playbook`](skills/job-application-playbook/SKILL.md) | Use this when you want to prepare an application for a specific job posting, for example when the user says go on one: company brief, tailored resume, hiring-team outreach draft, application tracker update, and later interview prep or offer handling for that role. |
| authoring | [`waveskill`](skills/waveskill/SKILL.md) | Use this when you want to write, audit, sanitize, or package a portable agent skill. Covers the Agent Skills specification, wavestack best practices and standards, frontmatter and trigger phrasing, removing personal or machine-specific details, bundling helper scripts, safety checks, and a pre-publish checklist. |

Categories:

- **research**: reading and gathering information from the web.
- **visuals**: making and finishing images, pixel art, ASCII art, and HDR media.
- **frontend**: visual effects and transitions for websites.
- **writing**: editing and rewriting prose so it reads clearly and naturally.
- **security**: checking untrusted messages and inputs before an agent reads or acts on them.
- **career**: preparing job applications, interviews, and offers.
- **authoring**: writing, auditing, and packaging reusable agent skills.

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

## Adding skills

See [CONTRIBUTING.md](CONTRIBUTING.md) for the category taxonomy, frontmatter rules, the [`templates/SKILL.md`](templates/SKILL.md) starter, and `npm run validate && npm test`.

## Standards

Skills follow the published [Agent Skills specification](https://agentskills.io/specification): `name` and `description` are required, `license` is optional, and wavestack's own fields (`category`, `version`) live under `metadata`. Descriptions follow [Anthropic's skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices): say what the skill does and when to use it.

## License

[MIT](LICENSE)
