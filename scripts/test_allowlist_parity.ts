/**
 * The Python gate, the TypeScript mirror, and migration 0089 must name the
 * same license strings. A live page loses its comparison group when one
 * copy is missing a string the others have.
 *
 * Run: npx tsx scripts/test_allowlist_parity.ts
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { listingBucket, LICENSE_TYPE_ALLOWLIST } from "../src/lib/facility/productionAllowList.ts";

const python = readFileSync("scrapers/recompute_publishable.py", "utf8");
const dict = python.slice(
  python.indexOf("LICENSE_TYPE_ALLOWLIST:"),
  python.indexOf("\n}", python.indexOf("LICENSE_TYPE_ALLOWLIST:")) + 2,
);
const pairs = [...dict.matchAll(/\n    "([A-Z]{2})": \(([\s\S]*?)\),/g)];
const fromPython: Record<string, string[]> = {};
for (const match of pairs) {
  fromPython[match[1]] = [...match[2].matchAll(/"([^"]+)"/g)].map((item) => item[1]);
}
assert.deepEqual(fromPython, LICENSE_TYPE_ALLOWLIST);

const migration = readFileSync("supabase/migrations/0089_peer_cohort_by_memory_care.sql", "utf8");
const sql = python.slice(python.indexOf("def new_home_rule_sql"), python.indexOf("\ndef license_type_sql"));
const added: Array<[string, Parameters<typeof listingBucket>[0]]> = [
  ["Assisted Living Facility - Type II", { stateCode: "UT", licenseType: "Assisted Living Facility - Type II", name: "Plain Home" }],
  ["Assisted Living Facility - Type I", { stateCode: "UT", licenseType: "Assisted Living Facility - Type I", name: "Plain Home" }],
  ["ALF**", { stateCode: "MO", moLevelOfCare: "ALF**", name: "Plain Home" }],
  ["PERSONAL CARE HOMES", { stateCode: "PA", licenseType: "PERSONAL CARE HOMES", name: "Plain Home" }],
  ["AFH", { stateCode: "WA", waFacilityType: "AFH", name: "Plain Home" }],
  ["ALE", { stateCode: "IL", licenseType: "ALE", name: "Plain Home" }],
];
for (const [needle, home] of added) {
  assert.equal(listingBucket(home), "elder", needle);
  assert.ok(sql.includes(needle), needle);
  assert.ok(migration.split(needle).length - 1 >= 2, needle);
}
assert.equal(listingBucket({ stateCode: "IL", licenseType: "ALE", name: "Youth House" }), "out");
assert.equal(
  listingBucket({ stateCode: "AZ", licenseType: "Assisted Living Home", name: "Advantage Home Care LLC" }),
  "elder",
);
assert.equal(
  listingBucket({ stateCode: "AZ", licenseType: "Assisted Living Center", name: "Advantage Home Care LLC" }),
  "out",
);
assert.equal(listingBucket({ stateCode: "WA", waFacilityType: "AFH", name: "A Home Care" }), "elder");
assert.equal(
  listingBucket({ stateCode: "AZ", licenseType: "Assisted Living Home", name: "Mary's Group Home" }),
  "out",
);
assert.equal(listingBucket({ stateCode: "WA", waFacilityType: "AFH", name: "A Behavioral Home" }), "out");
const homeCareKeep = "(state_code = 'AZ' AND btrim(license_type) = 'Assisted Living Home')";
assert.ok(python.includes(homeCareKeep));
assert.ok(sql.includes("_HOME_CARE_SQL"));
assert.ok(migration.split(homeCareKeep).length - 1 >= 2);

console.log("test_allowlist_parity: ok");
