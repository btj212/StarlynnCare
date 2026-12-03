/**
 * FAILS ON PURPOSE until Blake approves the license-type allow-list.
 *
 * Why this exists: an empty production allow-list lets every license type
 * through. This test stays red until the list in
 * scrapers/recompute_publishable.py is filled. The draft stand-in is not
 * that list. Do not empty the list to make this pass.
 *
 * Run: npx tsx scripts/test_production_allowlist_is_filled.ts
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const source = readFileSync("scrapers/recompute_publishable.py", "utf8");
const match = source.match(/LICENSE_TYPE_ALLOWLIST:\s*dict\[str,\s*tuple\[str,\s*\.\.\.\]\]\s*=\s*(\{[^}]*\})/);
assert.ok(match, "LICENSE_TYPE_ALLOWLIST was not found");
const body = (match?.[1] ?? "").replace(/#.*$/gm, "").replace(/\s/g, "");
assert.notEqual(
  body,
  "{}",
  "Production license-type allow-list is empty. Blake has not approved it. This test fails on purpose.",
);

console.log("test_production_allowlist_is_filled: ok");
