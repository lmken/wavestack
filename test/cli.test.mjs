import { test, beforeEach, afterEach } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, existsSync, readFileSync, writeFileSync, readdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { parseFrontmatter, validateSkills, containsLeakPattern } from "../src/skills.mjs";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const BIN = join(ROOT, "bin", "wavestack.mjs");
const ALL = ["asciify", "distortion-waves", "eval-builder", "hdr-video-glow", "humanize", "inbox-injection-screening", "job-application-playbook", "liquid-glass-refraction", "pixel-art-craft", "read-x-post", "software-factory", "waveskill"];

let cwd;
beforeEach(() => { cwd = mkdtempSync(join(tmpdir(), "wavestack-test-")); });
afterEach(() => { rmSync(cwd, { recursive: true, force: true }); });

function run(...args) {
  const r = spawnSync(process.execPath, [BIN, ...args], { cwd, encoding: "utf8" });
  return { code: r.status, out: r.stdout, err: r.stderr };
}

test("root --help lists commands", () => {
  for (const args of [[], ["--help"], ["-h"]]) {
    const r = run(...args);
    assert.equal(r.code, 0);
    for (const c of ["list", "show", "install", "validate"]) assert.match(r.out, new RegExp("\\b" + c + "\\b"));
    assert.match(r.out, /--dry-run/);
  }
});

test("subcommand --help works for each command", () => {
  for (const c of ["list", "show", "install", "validate"]) {
    const r = run(c, "--help");
    assert.equal(r.code, 0, c);
    assert.match(r.out, new RegExp("wavestack " + c));
  }
  assert.match(run("install", "--help").out, /--force/);
});

test("--version prints package version", () => {
  const r = run("--version");
  assert.equal(r.code, 0);
  assert.equal(r.out.trim(), JSON.parse(readFileSync(join(ROOT, "package.json"), "utf8")).version);
});

test("list groups skills by category", () => {
  const r = run("list");
  assert.equal(r.code, 0);
  const idx = ["research", "visuals", "frontend", "writing", "security", "career", "authoring", "engineering"].map((c) => r.out.search(new RegExp("^" + c + "\\b", "m")));
  assert.ok(idx.every((i) => i >= 0), r.out);
  assert.ok(idx.every((v, i) => i === 0 || idx[i - 1] < v));
  assert.ok(r.out.indexOf("humanize") > idx[3]);
  for (const s of ALL) assert.match(r.out, new RegExp("\\b" + s + "\\b"));
  assert.ok(r.out.indexOf("pixel-art-craft") > idx[1] && r.out.indexOf("pixel-art-craft") < idx[2]);
});

test("list --category filters", () => {
  const r = run("list", "--category", "frontend");
  assert.equal(r.code, 0);
  assert.match(r.out, /liquid-glass-refraction/);
  assert.match(r.out, /distortion-waves/);
  assert.doesNotMatch(r.out, /read-x-post/);
  const eq = run("list", "--category=visuals");
  assert.equal(eq.code, 0);
  assert.match(eq.out, /asciify/);
});

test("list --category with unknown category gives actionable error", () => {
  const r = run("list", "--category", "nope");
  assert.equal(r.code, 1);
  assert.match(r.err, /Unknown category 'nope'/);
  assert.match(r.err, /Valid categories: research, visuals, frontend, writing, security, career, authoring, engineering/);
});

test("list --json returns structured categories", () => {
  const r = run("list", "--json");
  assert.equal(r.code, 0);
  const data = JSON.parse(r.out);
  assert.ok(Array.isArray(data.categories));
  const names = data.categories.flatMap((c) => c.skills.map((s) => s.name)).sort();
  assert.deepEqual(names, ALL);
  for (const c of data.categories) for (const s of c.skills) {
    assert.equal(s.category, c.category);
    assert.match(s.description, /^Use this when you want /);
  }
});

test("writing category lists and installs humanize", () => {
  const r = run("list", "--category", "writing");
  assert.equal(r.code, 0, r.err);
  assert.match(r.out, /\bhumanize\b/);
  for (const s of ALL.filter((x) => x !== "humanize")) assert.doesNotMatch(r.out, new RegExp("\\b" + s + "\\b"));
  const j = JSON.parse(run("list", "--json").out);
  assert.deepEqual(j.categories.map((c) => c.category), ["research", "visuals", "frontend", "writing", "security", "career", "authoring", "engineering"]);
  const w = j.categories.find((c) => c.category === "writing");
  assert.deepEqual(w.skills.map((s) => s.name), ["humanize"]);
  const show = JSON.parse(run("show", "humanize", "--json").out);
  assert.equal(show.category, "writing");
  assert.equal(show.license, "MIT");
  assert.equal(show.version, "0.1.1");
  assert.match(show.description, /^Use this when you want to rewrite AI-sounding prose/);
  assert.match(show.content, /## Forward slashes/);
  assert.ok(show.content.includes("`love/life`, not `love / life`"));
  assert.doesNotMatch(show.content, /[^(\s]—[^)\s]/);
  const inst = run("install", "--all", "--category", "writing", "--dir", "w");
  assert.equal(inst.code, 0, inst.err);
  assert.deepEqual(readdirSync(join(cwd, "w")), ["humanize"]);
  const { data } = parseFrontmatter(readFileSync(join(cwd, "w", "humanize", "SKILL.md"), "utf8"));
  assert.equal(data.name, "humanize");
  assert.equal(data.metadata.category, "writing");
});

test("show prints full markdown", () => {
  const r = run("show", "read-x-post");
  assert.equal(r.code, 0);
  assert.equal(r.out.trim(), readFileSync(join(ROOT, "skills", "read-x-post", "SKILL.md"), "utf8").trim());
});

test("show --json returns parsed fields", () => {
  const r = run("show", "pixel-art-craft", "--json");
  assert.equal(r.code, 0);
  const d = JSON.parse(r.out);
  assert.equal(d.name, "pixel-art-craft");
  assert.equal(d.category, "visuals");
  assert.match(d.description, /^Use this when/);
  assert.match(d.content, /^---\nname: pixel-art-craft/);
  assert.deepEqual(d.files, ["pixel_check.py"]);
});

test("show unknown skill lists available skills", () => {
  const r = run("show", "read-x-psot");
  assert.equal(r.code, 1);
  assert.match(r.err, /Unknown skill 'read-x-psot'/);
  assert.match(r.err, /Did you mean: read-x-post/);
  assert.match(r.err, /wavestack list/);
});

test("show missing argument gives usage", () => {
  const r = run("show");
  assert.equal(r.code, 1);
  assert.match(r.err, /Usage: wavestack show <skill>/);
});

test("show rejects path traversal", () => {
  const r = run("show", "../package.json");
  assert.equal(r.code, 1);
  assert.match(r.err, /Invalid skill name/);
});

test("install --dry-run writes nothing", () => {
  const r = run("install", "read-x-post", "--dry-run");
  assert.equal(r.code, 0);
  assert.match(r.out, /Dry run/);
  assert.match(r.out, /would-install/);
  assert.equal(existsSync(join(cwd, ".agents")), false);
  const j = JSON.parse(run("install", "--all", "--dry-run", "--json").out);
  assert.equal(j.dryRun, true);
  assert.equal(j.installed.length, ALL.length);
  assert.equal(existsSync(join(cwd, ".agents")), false);
});

test("install copies skill folder including helper files to default dir", () => {
  const r = run("install", "pixel-art-craft");
  assert.equal(r.code, 0, r.err);
  const dest = join(cwd, ".agents", "skills", "pixel-art-craft");
  assert.equal(readFileSync(join(dest, "SKILL.md"), "utf8"), readFileSync(join(ROOT, "skills", "pixel-art-craft", "SKILL.md"), "utf8"));
  assert.ok(existsSync(join(dest, "pixel_check.py")));
});

test("install refuses to overwrite unless --force", () => {
  assert.equal(run("install", "read-x-post").code, 0);
  const marker = join(cwd, ".agents", "skills", "read-x-post", "SKILL.md");
  writeFileSync(marker, "local edit\n");
  const r = run("install", "read-x-post");
  assert.equal(r.code, 1);
  assert.match(r.err, /'read-x-post' already exists at/);
  assert.match(r.err, /Re-run with --force to overwrite it, or use --dir <other-path>/);
  assert.equal(readFileSync(marker, "utf8"), "local edit\n");
  const dry = run("install", "read-x-post", "--dry-run");
  assert.equal(dry.code, 1);
  const j = run("install", "read-x-post", "--json");
  assert.equal(j.code, 1);
  assert.match(JSON.parse(j.err).error.hint, /--force/);
  const f = run("install", "read-x-post", "--force");
  assert.equal(f.code, 0, f.err);
  assert.match(f.out, /overwrite/);
  assert.match(readFileSync(marker, "utf8"), /^---\nname: read-x-post/);
});

test("install --all is all-or-nothing on conflicts", () => {
  assert.equal(run("install", "asciify").code, 0);
  const r = run("install", "--all");
  assert.equal(r.code, 1);
  assert.equal(existsSync(join(cwd, ".agents", "skills", "read-x-post")), false);
  const ok = run("install", "--all", "--force", "--json");
  assert.equal(ok.code, 0, ok.err);
  assert.deepEqual(readdirSync(join(cwd, ".agents", "skills")).sort(), ALL);
});

test("install --all --category and --dir", () => {
  const r = run("install", "--all", "--category", "frontend", "--dir", "custom/skills");
  assert.equal(r.code, 0, r.err);
  assert.deepEqual(readdirSync(join(cwd, "custom", "skills")).sort(), ["distortion-waves", "liquid-glass-refraction"]);
});

test("install argument errors are actionable", () => {
  let r = run("install");
  assert.equal(r.code, 1);
  assert.match(r.err, /wavestack install --all/);
  r = run("install", "nope");
  assert.equal(r.code, 1);
  assert.match(r.err, /Unknown skill 'nope'/);
  r = run("install", "read-x-post", "--all");
  assert.equal(r.code, 1);
  assert.match(r.err, /not both/);
  r = run("install", "read-x-post", "--dir");
  assert.equal(r.code, 1);
  assert.match(r.err, /needs a value/);
});

test("unknown command and option point to --help", () => {
  let r = run("lst");
  assert.equal(r.code, 1);
  assert.match(r.err, /Unknown command 'lst'/);
  assert.match(r.err, /Did you mean 'list'/);
  r = run("list", "--jsn");
  assert.equal(r.code, 1);
  assert.match(r.err, /Unknown option '--jsn'/);
  assert.match(r.err, /wavestack list --help/);
});

test("validate passes for bundled skills (CLI and npm script)", () => {
  const r = run("validate");
  assert.equal(r.code, 0, r.out + r.err);
  assert.match(r.out, new RegExp("All " + ALL.length + " skills pass"));
  const j = JSON.parse(run("validate", "--json").out);
  assert.equal(j.ok, true);
  const s = spawnSync(process.execPath, [join(ROOT, "scripts", "validate-skills.mjs")], { cwd, encoding: "utf8" });
  assert.equal(s.status, 0, s.stdout + s.stderr);
});

test("validate catches bad frontmatter, mismatched names, bad categories and leaks", () => {
  const skills = join(cwd, "skills");
  const mk = (slug, fm, body = "# Body\n") => {
    const d = join(skills, slug);
    spawnSync("mkdir", ["-p", d]);
    writeFileSync(join(d, "SKILL.md"), "---\n" + fm + "\n---\n" + body);
  };
  mk("good-skill", 'name: good-skill\ndescription: "Use this when you want to test."\nmetadata:\n  category: visuals');
  mk("Bad_Name", 'name: Bad_Name\ndescription: "Does things."\ncategory: mystery');
  mk("wrong-folder", 'name: another-name\ndescription: "Use this when you want to test."\nmetadata:\n  category: visuals');
  mk("leaky", 'name: leaky\ndescription: "Use this when you want to leak."\nmetadata:\n  category: visuals', "path /work" + "space/secret\n");
  mk("broken", "name: [oops", "");
  const res = validateSkills(skills);
  assert.equal(res.ok, false);
  const by = Object.fromEntries(res.skills.map((s) => [s.slug, s.errors.join(" | ")]));
  assert.deepEqual(by["good-skill"], "");
  assert.match(by["Bad_Name"], /lowercase kebab-case/);
  assert.match(by["wrong-folder"], /must match the folder name/);
  assert.match(by["Bad_Name"], /trigger phrasing/);
  assert.match(by["Bad_Name"], /top-level 'category'/);
  assert.match(by["leaky"], /personal\/internal string/);
  assert.match(by["broken"], /invalid frontmatter|missing/);
});

test("frontmatter parser handles folded descriptions and metadata", () => {
  const { data, body } = parseFrontmatter("---\nname: a\ndescription: >-\n  Use this when\n  you want.\nmetadata:\n  category: research\n  version: \"0.1.0\"\n---\n# Hi\n");
  assert.equal(data.description, "Use this when you want.");
  assert.deepEqual(data.metadata, { category: "research", version: "0.1.0" });
  assert.equal(body, "# Hi\n");
  assert.throws(() => parseFrontmatter("# no frontmatter\n"));
});

test("security and career categories list and install their skills", () => {
  for (const [cat, skill, extra] of [["security", "inbox-injection-screening", "screen_email.py"], ["career", "job-application-playbook", null]]) {
    const r = run("list", "--category", cat);
    assert.equal(r.code, 0, r.err);
    assert.match(r.out, new RegExp("\\b" + skill + "\\b"));
    for (const s of ALL.filter((x) => x !== skill)) assert.doesNotMatch(r.out, new RegExp("\\b" + s + "\\b"));
    const show = JSON.parse(run("show", skill, "--json").out);
    assert.equal(show.category, cat);
    assert.equal(show.license, "MIT");
    const inst = run("install", skill, "--dir", cat + "-dir");
    assert.equal(inst.code, 0, inst.err);
    assert.deepEqual(readdirSync(join(cwd, cat + "-dir")), [skill]);
    if (extra) assert.ok(existsSync(join(cwd, cat + "-dir", skill, extra)));
  }
});

test("plain-word leak checks match whole words only", () => {
  // Generic fixtures: a plain alphabetic pattern, and patterns with symbols.
  assert.equal(containsLeakPattern("a category of things", "cat"), false);
  assert.equal(containsLeakPattern("concatenate", "cat"), false);
  assert.equal(containsLeakPattern("the Cat sat", "cat"), true);
  assert.equal(containsLeakPattern("(cat)", "cat"), true);
  assert.equal(containsLeakPattern("xx/cat/yy", "/cat/"), true);
  assert.equal(containsLeakPattern("a-cat-b", "a-cat"), true);
});

test("authoring category lists and installs waveskill", () => {
  const r = run("list", "--category", "authoring");
  assert.equal(r.code, 0, r.err);
  assert.match(r.out, /\bwaveskill\b/);
  for (const s of ALL.filter((x) => x !== "waveskill")) assert.doesNotMatch(r.out, new RegExp("\\b" + s + "\\b"));
  const show = JSON.parse(run("show", "waveskill", "--json").out);
  assert.equal(show.category, "authoring");
  assert.equal(show.license, "MIT");
  assert.equal(show.version, "0.1.0");
  assert.match(show.description, /^Use this when you want to /);
  const inst = run("install", "waveskill", "--dir", "a");
  assert.equal(inst.code, 0, inst.err);
  assert.deepEqual(readdirSync(join(cwd, "a")), ["waveskill"]);
});

test("engineering category installs the complete Software Factory skill", () => {
  const r = run("list", "--category", "engineering");
  assert.equal(r.code, 0, r.err);
  assert.match(r.out, /software-factory/);
  const show = JSON.parse(run("show", "software-factory", "--json").out);
  assert.equal(show.category, "engineering");
  assert.match(show.description, /bot/);
  assert.equal(run("install", "software-factory").code, 0);
  const target = join(cwd, ".agents", "skills", "software-factory");
  for (const file of [
    "SKILL.md", "agents/openai.yaml", "references/contracts.md",
    "references/operations.md", "references/review.md", "scripts/contracts.py",
    "references/delivery.md", "references/learning.md", "scripts/workflow.py",
    "scripts/factory.py", "scripts/review.py", "scripts/test_factory.py",
  ]) {
    assert.equal(readFileSync(join(target, file), "utf8"), readFileSync(join(ROOT, "skills", "software-factory", file), "utf8"));
  }
});

test("eval-builder replaces evals while preserving the old CLI spelling", () => {
  const current = run("show", "eval-builder", "--json");
  assert.equal(current.code, 0, current.err);
  assert.equal(JSON.parse(current.out).name, "eval-builder");
  assert.equal(run("show", "evals", "--json").out, current.out);
  assert.equal(run("install", "evals", "--dir", "skills").code, 0);
  assert.deepEqual(readdirSync(join(cwd, "skills")), ["eval-builder"]);
  assert.equal(run("install", "eval-builder", "--dir", "skills").code, 1);
});

test("a previous evals install survives a forced upgrade", () => {
  mkdirSync(join(cwd, "evals", "scripts"), { recursive: true });
  writeFileSync(join(cwd, "evals", "scripts", "evals.py"), "");
  const old = join(cwd, "evals", "SKILL.md");
  writeFileSync(old, "local edits");
  const result = run("install", "--all", "--force", "--dir", ".");
  assert.equal(result.code, 1);
  assert.match(result.err, /renamed to 'eval-builder'/);
  assert.deepEqual(readdirSync(cwd), ["evals"]);
  assert.equal(readFileSync(old, "utf8"), "local edits");
});
