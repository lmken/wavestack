<p align="center"><img src="assets/banner.png" alt="wavestack: A categorized collection of skills for AI agents" width="100%"></p>

# wavestack

A categorized collection of [Agent Skills](https://agentskills.io/specification) for AI agents, paired with a zero-dependency CLI to list, read, install, and validate them.

Skills live in `skills/<name>/SKILL.md`, so standard skill loaders and `npx skills add` pick them up automatically.

## Skills

Browse by category ([Research](#research), [Visuals](#visuals), [Frontend](#frontend), [Writing](#writing), [Security](#security), [Career](#career), [Authoring](#authoring), and [Engineering](#engineering)), or run `npx wavestack list` (with `--category <cat>` or `--json`) from the terminal.

### Research
Reading and gathering information from the web.

- [`read-x-post`](skills/read-x-post/SKILL.md): Read public X posts or URLs as text or JSON through the FxTwitter API, with `x.txt.mn` as a fallback, with no X API required.

### Visuals
Making and finishing images, pixel art, ASCII art, and HDR media.

- [`asciify`](skills/asciify/SKILL.md): Turn an existing photo, painting, or video into colored, edge-aware ASCII art as a PNG or looping MP4.
- [`hdr-video-glow`](skills/hdr-video-glow/SKILL.md): Make SDR videos or stills glow above UI white on iPhones and X, outputting HLG HDR video, Ultra HDR JPEG, or PQ HEIC.
- [`pixel-art-craft`](skills/pixel-art-craft/SKILL.md): Build, clean up, or animate grid-aligned pixel art that holds up through upscaling and social compression.

### Frontend
Visual effects and transitions for websites.

- [`distortion-waves`](skills/distortion-waves/SKILL.md): Add a WebGL distortion-wave view transition anchored to the button, pill, or card that triggered it.
- [`liquid-glass-refraction`](skills/liquid-glass-refraction/SKILL.md): Build optical liquid-glass cards and pills using SVG rim refraction in Chromium and a WebGL fallback on iOS, Safari, and Firefox.

### Writing
Editing and rewriting prose so it reads clearly and naturally.

- [`humanize`](skills/humanize/SKILL.md): Rewrite AI-sounding prose into direct, natural writing without changing the facts.

### Security
Checking untrusted messages and inputs before an agent reads or acts on them.

- [`inbox-injection-screening`](skills/inbox-injection-screening/SKILL.md): Screen inbound emails, DMs, or pasted messages for hidden prompt injection and returns a safe visible-only copy.

### Career
Preparing job applications, interviews, and offers.

- [`job-application-playbook`](skills/job-application-playbook/SKILL.md): Run a job application workflow covering the company brief, tailored resume, hiring-team outreach, tracker update, and interview prep.

### Authoring
Writing, auditing, and packaging reusable agent skills.

- [`waveskill`](skills/waveskill/SKILL.md): Write, audit, sanitize, and package portable agent skills to wavestack's standard.

### Engineering
Coordinating software development, testing, review, and release.

- [`eval-builder`](skills/eval-builder/SKILL.md): Design cases, challenge graders with valid and faulty answers, and find swaps that catch more defects.
- [`software-factory`](skills/software-factory/SKILL.md): Verify Git changes, tests, and documentation with independent review. Add specialist teams or unattended routing as needed.

## Install skills into a project

With the wavestack CLI (copies skills into `./.agents/skills` by default):

```sh
npx wavestack list                  # see every skill, grouped by category
npx wavestack install read-x-post       # install one skill
npx wavestack install --all         # install all of them
npx wavestack install --all --dir .claude/skills
```

You can also install straight from GitHub with the [skills](https://www.npmjs.com/package/skills) CLI:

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

`install` never overwrites an existing skill folder unless you pass `--force`, and it checks every conflict before writing anything. Every command supports `--help`, and errors tell you what to run instead.

## Evaluations

Install the skill with `npx wavestack install eval-builder`. The CLI still accepts the previous name, `evals`. To upgrade an existing installation, move the old `evals` folder outside your skills directory first. Then install `eval-builder` and reapply any local edits.

From a source checkout, run `npm run evals` with Python 3.10+ and Git. The [evaluation guide](https://github.com/lmken/wavestack/tree/main/evals) covers offline checks, capability trials, and paired comparisons. The full suite stays out of installed skills and the npm tarball.

## Standards

Every skill in wavestack follows [`waveskill`](skills/waveskill/SKILL.md), which combines the [Agent Skills specification](https://agentskills.io/specification), Anthropic's skill-authoring best practices, frontmatter and trigger discipline, portability and leak checks, and automated validation through `npm run check`.

## License

[MIT](LICENSE)
