#!/usr/bin/env node
/**
 * Merge the group manifests (manifest.<group>.json) written by tangkap-layar.mjs into one manifest.json.
 *
 * Fails (exit 1, nothing written) when an entry id appears in more than one group manifest, when an entry has no
 * PNG file next to the manifests, or when no group manifest exists. manifest.json is replaced atomically.
 *
 * Environment:
 *   OUT_DIR   folder with the manifests and PNG files (default docs/dokumen-formal/screenshots)
 * Exit code: 0 merged, 1 duplicate ids or missing files, 2 usage/setup problem.
 */
import { existsSync, readFileSync, readdirSync, renameSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const OUT_DIR = resolve(process.env.OUT_DIR ?? join(HERE, "..", "..", "docs", "dokumen-formal", "screenshots"));
const GROUP_FILE = /^manifest\.([a-z0-9_-]+)\.json$/;

function fail(code, message) {
  console.error(`error: ${message}`);
  process.exit(code);
}

if (!existsSync(OUT_DIR)) fail(2, `output folder not found: ${OUT_DIR}`);
const groupFiles = readdirSync(OUT_DIR).filter((name) => GROUP_FILE.test(name)).sort();
if (!groupFiles.length) fail(2, `no manifest.<group>.json in ${OUT_DIR}`);

const owner = new Map();
const entries = [];
const problems = [];
for (const name of groupFiles) {
  let list;
  try {
    list = JSON.parse(readFileSync(join(OUT_DIR, name), "utf8"));
  } catch (error) {
    fail(2, `cannot read ${name}: ${error.message}`);
  }
  if (!Array.isArray(list)) fail(2, `${name} must contain a JSON array`);
  for (const entry of list) {
    if (!entry?.id) fail(2, `${name} has an entry without an id`);
    if (owner.has(entry.id)) problems.push(`duplicate id ${entry.id} in ${owner.get(entry.id)} and ${name}`);
    else owner.set(entry.id, name);
    if (!existsSync(join(OUT_DIR, `${entry.id}.png`))) problems.push(`${name}: ${entry.id}.png is missing`);
    entries.push(entry);
  }
}
if (problems.length) {
  console.error(`${problems.length} problem(s); manifest.json left untouched:`);
  for (const problem of problems) console.error(`  - ${problem}`);
  process.exit(1);
}

entries.sort((a, b) => a.id.localeCompare(b.id));
const staged = join(OUT_DIR, `.manifest.${process.pid}.tmp`);
writeFileSync(staged, JSON.stringify(entries, null, 2) + "\n");
renameSync(staged, join(OUT_DIR, "manifest.json"));
console.log(`manifest.json: ${entries.length} entries from ${groupFiles.length} group manifest(s) (${groupFiles.join(", ")})`);
