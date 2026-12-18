#!/usr/bin/env node
// npm run validate: checks every skills/<slug>/SKILL.md. Exits 1 on any error.
import { main } from "../src/cli.mjs";

process.exitCode = await main(["validate", ...process.argv.slice(2)]);
