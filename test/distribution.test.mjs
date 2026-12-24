import { test } from "node:test";
import assert from "node:assert/strict";
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { tmpdir } from "node:os";
import { spawnSync } from "node:child_process";
import { PACKAGE_ROOT, readPackage } from "../src/skills.mjs";

test("npm and the CLI only distribute reviewed files", (t) => {
  const cwd = mkdtempSync(join(tmpdir(), "wavestack-distribution-"));
  t.after(() => rmSync(cwd, { recursive: true, force: true }));
  const files = ["package.json", ...readPackage().files].sort();
  for (const file of files) {
    mkdirSync(dirname(join(cwd, file)), { recursive: true });
    copyFileSync(join(PACKAGE_ROOT, file), join(cwd, file));
  }
  const run = (bin, ...args) => spawnSync(bin, args, {
    cwd, encoding: "utf8", env: { ...process.env, npm_config_offline: "true", npm_config_cache: join(cwd, ".cache") },
  });
  const validate = () => run(process.execPath, "scripts/validate-skills.mjs");
  assert.equal(validate().status, 0);
  const canaries = [".env.local", "references/results/canary.json", "scripts/unknown.py", "transcripts/raw.txt"];
  for (const file of canaries) {
    const path = join(cwd, "skills/software-factory", file);
    mkdirSync(dirname(path), { recursive: true });
    writeFileSync(path, "private-canary");
  }
  const rejected = validate();
  assert.equal(rejected.status, 1);
  assert.doesNotMatch(rejected.stdout + rejected.stderr, /canary/);
  // Exercise npm's actual file selection independently of the prepack guard.
  const pack = run("npm", "pack", "--json", "--dry-run", "--ignore-scripts");
  assert.equal(pack.status, 0, pack.stderr);
  assert.deepEqual(JSON.parse(pack.stdout)[0].files.map(f => f.path).sort(), files);
  const install = run(process.execPath, "bin/wavestack.mjs", "install", "--all", "--dir", "installed", "--json");
  assert.equal(install.status, 0, install.stderr);
  const actual = JSON.parse(install.stdout).installed.flatMap(s => s.files.map(f => "skills/" + s.name + "/" + f));
  assert.deepEqual(actual.sort(), files.filter(f => f.startsWith("skills/")));
  for (const file of canaries) assert.equal(existsSync(join(cwd, "installed/software-factory", file)), false);
  for (const file of actual) {
    assert.deepEqual(readFileSync(join(cwd, file.replace(/^skills\//, "installed/"))), readFileSync(join(cwd, file)));
  }
  writeFileSync(join(cwd, "README.backup"), "private-canary");
  assert.match(validate().stdout, /root README/);
});
