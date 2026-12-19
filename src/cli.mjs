// wavestack CLI: argument parsing and output only. Logic lives in ./skills.mjs.
import { relative } from "node:path";
import {
  WavestackError, CATEGORIES, CATEGORY_ORDER, DEFAULT_INSTALL_DIR,
  readPackage, listSkills, groupByCategory, getSkill, assertCategory, installSkills, validateSkills,
} from "./skills.mjs";

const HELP = {
  root: `wavestack - a small, categorized collection of agent skills

Usage:
  wavestack <command> [options]

Commands:
  list                 List bundled skills, grouped by category
  show <skill>         Print a skill's full SKILL.md
  install <skill>      Copy a skill into your project (default: ./.agents/skills)
  install --all        Copy every skill (optionally filtered with --category)
  validate             Check every bundled skill against the Agent Skills spec

Options:
  -h, --help           Show help (also: wavestack <command> --help)
  -v, --version        Show the wavestack version
      --json           Machine-readable JSON output

Categories: ${CATEGORY_ORDER.join(", ")}

Examples:
  npx wavestack list
  npx wavestack list --category visuals
  npx wavestack show read-x-post
  npx wavestack install read-x-post --dry-run
  npx wavestack install --all --dir .claude/skills
`,
  list: `wavestack list - list bundled skills, grouped by category

Usage:
  wavestack list [--category <cat>] [--json]

Options:
      --category <cat>  Only show skills in this category (${CATEGORY_ORDER.join(", ")})
      --json            Output { categories: [{ category, description, skills: [...] }] }
  -h, --help            Show this help

Examples:
  wavestack list
  wavestack list --category frontend
  wavestack list --json
`,
  show: `wavestack show - print a skill's full SKILL.md

Usage:
  wavestack show <skill> [--json]

Options:
      --json     Output { name, category, description, license, version, content, files }
  -h, --help     Show this help

Examples:
  wavestack show read-x-post
  wavestack show pixel-art-craft --json
`,
  install: `wavestack install - copy skills into a project

Usage:
  wavestack install <skill> [options]
  wavestack install --all [--category <cat>] [options]

Options:
      --all             Install every skill
      --category <cat>  With --all: only skills in this category; with <skill>: must match
      --dir <path>      Target directory (default: ./${DEFAULT_INSTALL_DIR})
      --dry-run         Show what would be copied without writing anything
      --force           Overwrite a skill folder that already exists at the target
      --json            Output { dryRun, targetDir, installed: [{ name, to, action, files }] }
  -h, --help            Show this help

Existing skill folders are never overwritten unless --force is passed.
All conflicts are checked before anything is written.

Examples:
  wavestack install read-x-post --dry-run
  wavestack install read-x-post
  wavestack install --all --category visuals
  wavestack install asciify --dir .claude/skills --force
`,
  validate: `wavestack validate - check bundled skills against the Agent Skills spec

Usage:
  wavestack validate [--json]

Checks frontmatter, name/folder match, description rules, metadata.category,
and personal/internal strings. Exits 1 if any skill fails.

Options:
      --json     Output { ok, skillsDir, skills: [{ slug, errors, warnings }] }
  -h, --help     Show this help
`,
};

const SPEC = {
  list: { values: ["--category"], bools: ["--json"] },
  show: { values: [], bools: ["--json"] },
  install: { values: ["--category", "--dir"], bools: ["--all", "--dry-run", "--force", "--json"] },
  validate: { values: [], bools: ["--json"] },
};

function parseArgs(command, args) {
  const spec = SPEC[command];
  const opts = {};
  const positional = [];
  for (let i = 0; i < args.length; i++) {
    const a = args[i];
    if (a === "-h" || a === "--help") { opts.help = true; continue; }
    if (a.startsWith("--") && a.includes("=")) {
      const [k, ...rest] = a.split("=");
      if (!spec.values.includes(k)) throw unknownOption(command, k);
      opts[k.slice(2)] = rest.join("=");
      continue;
    }
    if (a.startsWith("-") && a !== "-") {
      if (spec.values.includes(a)) {
        const v = args[++i];
        if (v === undefined || v.startsWith("-")) throw new WavestackError("Option " + a + " needs a value.", "Usage: wavestack " + command + " ... " + a + " <value>. Run 'wavestack " + command + " --help'.", "MISSING_VALUE");
        opts[a.slice(2)] = v;
      } else if (spec.bools.includes(a)) {
        opts[a.slice(2)] = true;
      } else {
        throw unknownOption(command, a);
      }
      continue;
    }
    positional.push(a);
  }
  return { opts, positional };
}

function unknownOption(command, opt) {
  return new WavestackError("Unknown option '" + opt + "' for 'wavestack " + command + "'.", "Run 'wavestack " + command + " --help' to see supported options.", "UNKNOWN_OPTION");
}

function write(stream, s) { stream.write(s.endsWith("\n") ? s : s + "\n"); }

function rel(p) {
  const r = relative(process.cwd(), p);
  return r && !r.startsWith("..") ? r : p;
}

export async function main(argv) {
  let json = argv.includes("--json");
  try {
    const code = run(argv);
    return code;
  } catch (err) {
    const isKnown = err instanceof WavestackError;
    const message = isKnown ? err.message : "Unexpected error: " + (err && err.message ? err.message : String(err));
    const hint = isKnown ? err.hint : "Run 'wavestack --help' to see usage.";
    if (json) write(process.stderr, JSON.stringify({ error: { message, hint, code: isKnown ? err.code : "UNEXPECTED" } }, null, 2));
    else write(process.stderr, "Error: " + message + (hint ? "\n" + hint : ""));
    return 1;
  }
}

function run(argv) {
  const [first, ...rest] = argv;
  if (first === undefined) { write(process.stdout, HELP.root); return 0; }
  if (first === "-h" || first === "--help" || first === "help") {
    const sub = rest.find((x) => HELP[x] && x !== "root");
    write(process.stdout, sub ? HELP[sub] : HELP.root);
    return 0;
  }
  if (first === "-v" || first === "--version" || first === "version") { write(process.stdout, readPackage().version); return 0; }
  if (!SPEC[first]) {
    const close = Object.keys(SPEC).filter((c) => c[0] === first[0] || c.startsWith(first.slice(0, 2)));
    throw new WavestackError("Unknown command '" + first + "'." + (close.length ? " Did you mean '" + close[0] + "'?" : ""), "Commands: " + Object.keys(SPEC).join(", ") + ". Run 'wavestack --help'.", "UNKNOWN_COMMAND");
  }
  const { opts, positional } = parseArgs(first, rest);
  if (opts.help) { write(process.stdout, HELP[first]); return 0; }
  const json = !!opts.json;
  const out = (s) => write(process.stdout, s);

  if (first === "list") {
    if (positional.length) throw new WavestackError("'wavestack list' takes no positional arguments (got '" + positional[0] + "').", "To filter by category use 'wavestack list --category " + positional[0] + "'. To read a skill use 'wavestack show " + positional[0] + "'.", "EXTRA_ARG");
    let skills = listSkills();
    if (opts.category) { assertCategory(opts.category); skills = skills.filter((s) => s.category === opts.category); }
    const categories = groupByCategory(skills);
    if (json) { out(JSON.stringify({ categories }, null, 2)); return 0; }
    const lines = [];
    for (const g of categories) {
      lines.push(g.category + (g.description ? "  - " + g.description : ""));
      const w = Math.max(...g.skills.map((s) => s.name.length));
      for (const s of g.skills) lines.push("  " + s.name.padEnd(w) + "  " + s.description);
      lines.push("");
    }
    lines.push(skills.length + " skill" + (skills.length === 1 ? "" : "s") + ". Read one with 'wavestack show <skill>', install with 'wavestack install <skill>'.");
    out(lines.join("\n"));
    return 0;
  }

  if (first === "show") {
    if (!positional.length) throw new WavestackError("No skill given.", "Usage: wavestack show <skill>. Run 'wavestack list' to see available skills.", "NO_SKILL");
    if (positional.length > 1) throw new WavestackError("'wavestack show' takes one skill name.", "Usage: wavestack show <skill>.", "EXTRA_ARG");
    const s = getSkill(positional[0]);
    if (json) out(JSON.stringify({ name: s.name, category: s.category, description: s.description, license: s.license, version: s.version, content: s.content, files: s.files }, null, 2));
    else out(s.content.replace(/\n$/, ""));
    return 0;
  }

  if (first === "install") {
    if (positional.length > 1) throw new WavestackError("'wavestack install' takes at most one skill name.", "Usage: wavestack install <skill> or wavestack install --all.", "EXTRA_ARG");
    const res = installSkills({ selection: positional[0], all: !!opts.all, category: opts.category, dir: opts.dir, dryRun: !!opts["dry-run"], force: !!opts.force });
    if (json) { out(JSON.stringify(res, null, 2)); return 0; }
    const lines = [(res.dryRun ? "Dry run: nothing written. Would install " : "Installed ") + res.installed.length + " skill" + (res.installed.length === 1 ? "" : "s") + " into " + rel(res.targetDir) + ":"];
    for (const i of res.installed) lines.push("  " + i.action.padEnd(15) + " " + i.name + " -> " + rel(i.to) + " (" + i.files.length + " file" + (i.files.length === 1 ? "" : "s") + ")");
    if (res.dryRun) lines.push("Run again without --dry-run to install.");
    out(lines.join("\n"));
    return 0;
  }

  if (first === "validate") {
    if (positional.length) throw new WavestackError("'wavestack validate' takes no positional arguments.", "Usage: wavestack validate [--json].", "EXTRA_ARG");
    const res = validateSkills();
    if (json) out(JSON.stringify(res, null, 2));
    else {
      const lines = [];
      for (const s of res.skills) {
        lines.push((s.errors.length ? "FAIL " : "ok   ") + s.slug);
        for (const e of s.errors) lines.push("       error: " + e);
        for (const w of s.warnings) lines.push("       warning: " + w);
      }
      const bad = res.skills.filter((s) => s.errors.length).length;
      lines.push(res.ok ? "All " + res.skills.length + " skills pass." : bad + " of " + res.skills.length + " skills failed validation. Fix the errors above and run 'npm run validate' again.");
      out(lines.join("\n"));
    }
    return res.ok ? 0 : 1;
  }
  return 0;
}
