// wavestack core: discover, read, validate, and install bundled skills.
// Zero dependencies. Node >= 18.
import { existsSync, readdirSync, readFileSync, lstatSync, mkdirSync, copyFileSync, rmSync } from "node:fs";
import { dirname, join, resolve, relative, sep } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
export const PACKAGE_ROOT = resolve(HERE, "..");
export const SKILLS_DIR = join(PACKAGE_ROOT, "skills");
export const DEFAULT_INSTALL_DIR = join(".agents", "skills");

/** Documented category taxonomy, in display order. */
export const CATEGORIES = {
  research: "Reading and gathering information from the web.",
  visuals: "Making and finishing images, pixel art, ASCII art, and HDR media.",
  frontend: "Visual effects and transitions for websites.",
  writing: "Editing and rewriting prose so it reads clearly and naturally.",
  security: "Checking untrusted messages and inputs before an agent reads or acts on them.",
  career: "Preparing job applications, interviews, and offers.",
  authoring: "Writing, auditing, and packaging reusable agent skills.",
  engineering: "Coordinating software development, testing, review, and release.",
};
export const CATEGORY_ORDER = Object.keys(CATEGORIES);

/** Strings that must never ship inside a skill (case-insensitive). */
// Stored reversed so the published validator source does not itself contain these strings.
export const LEAK_PATTERNS = ["irua", "korg", "xob/emoh/", "/ecapskrow/", "em.duorhs", "354eca", "noisnecsa", "tniat", "ylimaf-omof", "@evaw"].map((s) => [...s].reverse().join(""));

export class WavestackError extends Error {
  constructor(message, hint = "", code = "ERROR") {
    super(message);
    this.name = "WavestackError";
    this.hint = hint;
    this.code = code;
  }
}

/**
 * True when text contains a leak pattern. Plain alphabetic patterns match only
 * as whole words (case-insensitive); patterns with punctuation, symbols, or
 * path separators keep substring matching.
 */
export function containsLeakPattern(text, pat) {
  const lower = String(text).toLowerCase();
  const p = pat.toLowerCase();
  if (/^[a-z]+$/.test(p)) return new RegExp("\\b" + p + "\\b").test(lower);
  return lower.includes(p);
}

export function readPackage() {
  return JSON.parse(readFileSync(join(PACKAGE_ROOT, "package.json"), "utf8"));
}

// ---------- frontmatter ----------

function unquote(v) {
  v = v.trim();
  if (v.length >= 2 && v.startsWith('"') && v.endsWith('"')) {
    return v.slice(1, -1).replace(/\\"/g, '"').replace(/\\\\/g, "\\");
  }
  if (v.length >= 2 && v.startsWith("'") && v.endsWith("'")) {
    return v.slice(1, -1).replace(/''/g, "'");
  }
  return v;
}

/**
 * Minimal YAML frontmatter parser for skill metadata.
 * Supports plain, quoted, folded (>) and literal (|) scalars, and one level of
 * nested maps (e.g. metadata:). Returns { data, body } or throws on malformed input.
 */
export function parseFrontmatter(text) {
  const src = text.replace(/^\uFEFF/, "").replace(/\r\n/g, "\n");
  if (!src.startsWith("---\n")) throw new Error("missing opening '---' frontmatter fence on line 1");
  const end = src.indexOf("\n---", 3);
  if (end === -1) throw new Error("missing closing '---' frontmatter fence");
  const block = src.slice(4, end + 1);
  const after = src.slice(end + 4);
  const body = after.startsWith("\n") ? after.slice(1) : after.replace(/^[^\n]*\n?/, "");
  const lines = block.split("\n");
  const data = {};
  let i = 0;
  const readBlockScalar = (indent, style) => {
    const out = [];
    while (i < lines.length) {
      const l = lines[i];
      if (l.trim() === "") { out.push(""); i++; continue; }
      const lead = l.match(/^ */)[0].length;
      if (lead <= indent) break;
      out.push(l.slice(indent + 2 > lead ? lead : indent + 2));
      i++;
    }
    while (out.length && out[out.length - 1] === "") out.pop();
    if (style === "|") return out.join("\n");
    let s = "";
    for (const part of out) s += part === "" ? "\n" : (s && !s.endsWith("\n") ? " " : "") + part;
    return s.trim();
  };
  while (i < lines.length) {
    const line = lines[i];
    if (line.trim() === "" || line.trim().startsWith("#")) { i++; continue; }
    if (/^ /.test(line)) throw new Error("unexpected indentation on frontmatter line: " + line.trim());
    const m = line.match(/^([A-Za-z0-9_-]+):(?:\s+(.*))?$/);
    if (!m) throw new Error("cannot parse frontmatter line: " + line.trim());
    const key = m[1];
    const rest = (m[2] ?? "").trim();
    i++;
    if (rest === "") {
      // Nested map or empty value.
      const map = {};
      let sawChild = false;
      while (i < lines.length && (/^ /.test(lines[i]) || lines[i].trim() === "")) {
        if (lines[i].trim() === "") { i++; continue; }
        const c = lines[i].match(/^ +([A-Za-z0-9_.-]+):(?:\s+(.*))?$/);
        if (!c) throw new Error("cannot parse nested frontmatter line: " + lines[i].trim());
        map[c[1]] = unquote(c[2] ?? "");
        sawChild = true;
        i++;
      }
      data[key] = sawChild ? map : "";
    } else if (/^[>|][-+]?$/.test(rest)) {
      data[key] = readBlockScalar(0, rest[0]);
    } else {
      // Plain scalar may continue on indented lines.
      let v = rest;
      while (i < lines.length && /^ +\S/.test(lines[i])) { v += " " + lines[i].trim(); i++; }
      data[key] = unquote(v);
    }
  }
  return { data, body };
}

function editDistance(a, b) {
  const dp = Array.from({ length: a.length + 1 }, (_, i) => [i, ...Array(b.length).fill(0)]);
  for (let j = 1; j <= b.length; j++) dp[0][j] = j;
  for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++) {
    dp[i][j] = Math.min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
  }
  return dp[a.length][b.length];
}

function categoryOf(data) {
  const meta = data.metadata && typeof data.metadata === "object" ? data.metadata : {};
  return meta.category || (typeof data.category === "string" ? data.category : "") || "uncategorized";
}

// ---------- discovery ----------

// Share npm's exact file allowlist. Never recursively install a working tree.
const published = new Set(readPackage().files);

function bundledFiles({ slug, dir }) {
  const prefix = "skills/" + slug + "/";
  const files = [...published].filter((f) => f.startsWith(prefix)).map((f) => f.slice(prefix.length));
  const actual = new Set(listFilesRecursive(dir));
  if (!files.includes("SKILL.md") || files.some((f) => !actual.has(f))) {
    throw new WavestackError("Incomplete skill bundle.", "Check package.json files and reinstall.", "BAD_BUNDLE");
  }
  return files.sort();
}

function listFilesRecursive(dir, base = dir) {
  const out = [];
  for (const e of readdirSync(dir, { withFileTypes: true })) {
    const p = join(dir, e.name);
    if (e.name === "__pycache__" || e.name === ".DS_Store") continue;
    if (e.isDirectory()) out.push(...listFilesRecursive(p, base));
    else if (e.isFile()) out.push(relative(base, p).split(sep).join("/"));
  }
  return out.sort();
}

export function listSkills(skillsDir = SKILLS_DIR) {
  if (!existsSync(skillsDir)) throw new WavestackError("Skills folder not found at " + skillsDir, "Reinstall wavestack: npx wavestack@latest list", "NO_SKILLS_DIR");
  const skills = [];
  for (const e of readdirSync(skillsDir, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
    if (!e.isDirectory()) continue;
    const file = join(skillsDir, e.name, "SKILL.md");
    if (!published.has("skills/" + e.name + "/SKILL.md") || !lstatSync(file, { throwIfNoEntry: false })?.isFile()) continue;
    const raw = readFileSync(file, "utf8");
    let data = {};
    try { data = parseFrontmatter(raw).data; } catch { data = {}; }
    const meta = data.metadata && typeof data.metadata === "object" ? data.metadata : {};
    skills.push({
      slug: e.name,
      name: typeof data.name === "string" && data.name ? data.name : e.name,
      category: categoryOf(data),
      description: typeof data.description === "string" ? data.description : "",
      version: meta.version || "",
      license: typeof data.license === "string" ? data.license : "",
      dir: join(skillsDir, e.name),
      file,
    });
  }
  const rank = (c) => { const i = CATEGORY_ORDER.indexOf(c); return i === -1 ? CATEGORY_ORDER.length : i; };
  return skills.sort((a, b) => rank(a.category) - rank(b.category) || a.category.localeCompare(b.category) || a.name.localeCompare(b.name));
}

export function groupByCategory(skills) {
  const groups = [];
  for (const s of skills) {
    let g = groups.find((x) => x.category === s.category);
    if (!g) { g = { category: s.category, description: CATEGORIES[s.category] || "", skills: [] }; groups.push(g); }
    g.skills.push({ name: s.name, category: s.category, description: s.description });
  }
  return groups;
}

export function assertSkillName(name) {
  if (!name || /[\\/]/.test(name) || name.includes("..") || name.startsWith(".")) {
    throw new WavestackError("Invalid skill name '" + name + "'. Skill names are plain slugs like 'read-x-post', not paths.", "Run 'wavestack list' to see available skills.", "BAD_NAME");
  }
}

export function getSkill(name, skillsDir = SKILLS_DIR) {
  assertSkillName(name);
  // Keep existing CLI invocations working without listing or installing a second copy.
  if (name === "evals" && skillsDir === SKILLS_DIR) name = "eval-builder";
  const skills = listSkills(skillsDir);
  const s = skills.find((x) => x.slug === name || x.name === name);
  if (!s) {
    const close = skills.map((x) => x.slug).filter((slug) => editDistance(slug, name) <= Math.max(2, Math.floor(slug.length / 3)) || slug.includes(name) || name.includes(slug));
    const hint = (close.length ? "Did you mean: " + close.join(", ") + "? " : "") + "Available skills: " + skills.map((x) => x.slug).join(", ") + ". Run 'wavestack list' to see them by category.";
    throw new WavestackError("Unknown skill '" + name + "'.", hint, "UNKNOWN_SKILL");
  }
  const raw = readFileSync(s.file, "utf8");
  let body = raw;
  try { body = parseFrontmatter(raw).body; } catch {}
  const files = bundledFiles(s).filter((f) => f !== "SKILL.md");
  return { ...s, content: raw, body, files };
}

export function assertCategory(category, skillsDir = SKILLS_DIR) {
  const present = [...new Set(listSkills(skillsDir).map((s) => s.category))];
  if (!present.includes(category) && !(category in CATEGORIES)) {
    throw new WavestackError("Unknown category '" + category + "'.", "Valid categories: " + CATEGORY_ORDER.join(", ") + ". Run 'wavestack list' to see skills by category.", "UNKNOWN_CATEGORY");
  }
}

// ---------- install ----------

export function installSkills({ selection, all = false, category, dir, dryRun = false, force = false, skillsDir = SKILLS_DIR, cwd = process.cwd() } = {}) {
  if (!all && !selection) {
    throw new WavestackError("No skill selected.", "Usage: wavestack install <skill> or wavestack install --all [--category <cat>]. Run 'wavestack list' to see available skills.", "NO_SELECTION");
  }
  if (all && selection) {
    throw new WavestackError("Pass either a skill name or --all, not both.", "Usage: wavestack install <skill> OR wavestack install --all [--category <cat>].", "CONFLICTING_SELECTION");
  }
  if (category) assertCategory(category, skillsDir);
  let chosen;
  if (all) {
    chosen = listSkills(skillsDir).filter((s) => !category || s.category === category);
    if (!chosen.length) throw new WavestackError("No skills found" + (category ? " in category '" + category + "'" : "") + ".", "Run 'wavestack list' to see available skills.", "EMPTY");
  } else {
    const s = getSkill(selection, skillsDir);
    if (category && s.category !== category) {
      throw new WavestackError("'" + s.slug + "' is in category '" + s.category + "', not '" + category + "'.", "Drop --category, or run 'wavestack install --all --category " + category + "'.", "CATEGORY_MISMATCH");
    }
    chosen = [s];
  }
  const targetDir = resolve(cwd, dir || DEFAULT_INSTALL_DIR);
  // Never create two active copies or remove an older installation with --force.
  if (skillsDir === SKILLS_DIR && chosen.some((s) => s.slug === "eval-builder") &&
      existsSync(join(targetDir, "evals", "SKILL.md")) &&
      existsSync(join(targetDir, "evals", "scripts", "evals.py"))) {
    throw new WavestackError("The skill 'evals' was renamed to 'eval-builder'. Nothing was installed.",
      "Move the old evals folder outside this skills directory before installing, or use --dir.", "RENAMED");
  }
  const plan = chosen.map((s) => {
    const to = join(targetDir, s.slug);
    const exists = existsSync(to);
    return { name: s.slug, from: s.dir, to, exists, files: bundledFiles(s) };
  });
  const conflicts = plan.filter((p) => p.exists);
  if (conflicts.length && !force) {
    const names = conflicts.map((p) => "'" + p.name + "'").join(", ");
    throw new WavestackError(
      names + (conflicts.length > 1 ? " already exist" : " already exists") + " at " + targetDir + ". Nothing was installed.",
      "Re-run with --force to overwrite " + (conflicts.length > 1 ? "them" : "it") + ", or use --dir <other-path> to install somewhere else.",
      "EXISTS",
    );
  }
  const installed = plan.map((p) => ({
    name: p.name,
    to: p.to,
    action: dryRun ? (p.exists ? "would-overwrite" : "would-install") : p.exists ? "overwrite" : "install",
    files: p.files,
  }));
  if (!dryRun) {
    mkdirSync(targetDir, { recursive: true });
    for (const p of plan) {
      if (p.exists) rmSync(p.to, { recursive: true, force: true });
      for (const file of p.files) {
        const dest = join(p.to, file);
        mkdirSync(dirname(dest), { recursive: true });
        copyFileSync(join(p.from, file), dest);
      }
    }
  }
  return { dryRun, targetDir, installed };
}

// ---------- validation ----------

const NAME_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const TRIGGER_RE = /\buse (this|it) when\b|\buse when\b|\bwhen (the user|someone|you)\b/i;
const SPEC_TOP_LEVEL = new Set(["name", "description", "license", "compatibility", "metadata", "allowed-tools"]);

/** Validate every skill folder under skillsDir. Returns { ok, skills: [{ slug, errors, warnings }] }. */
export function validateSkills(skillsDir = SKILLS_DIR) {
  const results = [];
  const bundled = resolve(skillsDir) === SKILLS_DIR;
  const dirs = readdirSync(skillsDir, { withFileTypes: true }).filter((e) => e.isDirectory()).map((e) => e.name).sort();
  for (const slug of dirs) {
    const errors = [];
    const warnings = [];
    const dir = join(skillsDir, slug);
    const file = join(dir, "SKILL.md");
    if (bundled && !published.has("skills/" + slug + "/SKILL.md")) {
      results.push({ slug: "(package)", errors: ["Unlisted skill. Review package.json files."], warnings });
      continue;
    }
    if (!lstatSync(file, { throwIfNoEntry: false })?.isFile()) { results.push({ slug, errors: ["missing regular SKILL.md"], warnings }); continue; }
    const raw = readFileSync(file, "utf8");
    let parsed;
    try { parsed = parseFrontmatter(raw); } catch (e) { results.push({ slug, errors: ["invalid frontmatter: " + e.message], warnings }); continue; }
    const d = parsed.data;
    // name
    if (typeof d.name !== "string" || !d.name) errors.push("missing 'name'");
    else {
      if (d.name.length > 64) errors.push("'name' is longer than 64 characters");
      if (!NAME_RE.test(d.name)) errors.push("'name' must be lowercase kebab-case (a-z, 0-9, single hyphens, no leading/trailing hyphen)");
      if (d.name !== slug) errors.push("'name' (" + d.name + ") must match the folder name (" + slug + ")");
      if (/(^|-)(anthropic|claude)(-|$)/.test(d.name)) errors.push("'name' contains a reserved word (anthropic, claude)");
    }
    if (!NAME_RE.test(slug) || slug.length > 64) errors.push("folder name '" + slug + "' is not a valid skill slug");
    // description
    if (typeof d.description !== "string" || !d.description.trim()) errors.push("missing or empty 'description'");
    else {
      if (d.description.length > 1024) errors.push("'description' is longer than 1024 characters");
      if (!TRIGGER_RE.test(d.description)) errors.push("'description' needs clear trigger phrasing, e.g. \"Use this when you want to ...\"");
      if (/[<>]/.test(d.description)) warnings.push("'description' contains angle brackets; the spec advises against XML tags");
    }
    // license / compatibility
    if (d.compatibility !== undefined && (typeof d.compatibility !== "string" || d.compatibility.length > 500)) errors.push("'compatibility' must be a string of at most 500 characters");
    // metadata
    const meta = d.metadata;
    if (meta === undefined) errors.push("missing 'metadata.category'" + (d.category ? " (found a top-level 'category'; move it under metadata)" : ""));
    else if (typeof meta !== "object") errors.push("'metadata' must be a map of string keys to string values" + (d.category ? " (found a top-level 'category'; move it under metadata)" : ""));
    else {
      if (!meta.category) errors.push("missing 'metadata.category'" + (d.category ? " (found a top-level 'category'; move it under metadata)" : ""));
      else if (!(meta.category in CATEGORIES)) errors.push("'metadata.category' (" + meta.category + ") is not a documented category: " + CATEGORY_ORDER.join(", "));
      for (const [k, v] of Object.entries(meta)) if (typeof v !== "string") errors.push("'metadata." + k + "' must be a string");
    }
    if (d.category !== undefined) warnings.push("top-level 'category' is not a spec field; use metadata.category");
    for (const k of Object.keys(d)) if (!SPEC_TOP_LEVEL.has(k) && k !== "category") warnings.push("top-level '" + k + "' is not a standard Agent Skills field; custom fields belong under metadata");
    if (!parsed.body.trim()) errors.push("SKILL.md body is empty");
    // Scan reviewed files only. Keep names of unlisted files out of logs.
    for (const f of listFilesRecursive(dir)) {
      if (bundled && !published.has("skills/" + slug + "/" + f)) {
        errors.push("Unlisted file. Move private artifacts outside skills or list reviewed files in package.json.");
        continue;
      }
      const p = join(dir, f);
      if (lstatSync(p).size > 5_000_000) continue;
      const buf = readFileSync(p);
      if (buf.includes(0)) continue; // binary
      const lower = buf.toString("utf8").toLowerCase();
      if (LEAK_PATTERNS.some((pat) => containsLeakPattern(lower, pat) || containsLeakPattern(f, pat))) {
        errors.push("A skill file or its name contains a personal/internal string.");
      }
    }
    results.push({ slug, errors, warnings });
  }
  if (bundled) {
    // npm includes root README and license variants even when omitted from files.
    if (readdirSync(PACKAGE_ROOT).some((f) => /^(readme|licen[cs]e|copying)(\.|$)/i.test(f) && !published.has(f))) {
      results.push({ slug: "(package)", errors: ["Unlisted root README or license variant. Move it before packing."], warnings: [] });
    }
    if ([...published].some((f) => !lstatSync(join(PACKAGE_ROOT, f), { throwIfNoEntry: false })?.isFile())) {
      results.push({ slug: "(package)", errors: ["Missing or non-regular file listed in package.json."], warnings: [] });
    }
  }
  if (!dirs.length) results.push({ slug: "(none)", errors: ["no skill folders found in " + skillsDir], warnings: [] });
  return { ok: results.every((r) => r.errors.length === 0), skillsDir, skills: results };
}
