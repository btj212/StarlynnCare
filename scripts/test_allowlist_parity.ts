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
import { eligibleUnderNewGate, cohortSeverityStats, valueRulePasses } from "../src/lib/facility/peerCohort.ts";
import {
  ANY_INSPECTION_EXISTS_SQL,
  hasAnyInspection,
  inspectionCountFromQuery,
} from "../src/lib/facility/inspectionPresence.ts";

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
  listingBucket({
    stateCode: "AZ",
    licenseType: "Assisted Living Center",
    name: "Synthetic Plaza Home Care",
  }),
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

const live = {
  id: "live",
  beds: 10,
  servesMemoryCare: true,
  licenseStatus: "LICENSED",
  mcReviewStatus: null,
  fresh: false,
  publishable: true,
  stateCode: "AZ",
  licenseType: "Assisted Living Home",
  name: "Sakina Assisted Living Care LLC",
};
const complete = {
  phone: "555-0100",
  street: "1 Main St",
  latitude: 33.4,
  longitude: -112,
  freshVisit: true,
  reportOrDeficiency: true,
};
const mc = {
  id: "mc-new",
  beds: 12,
  servesMemoryCare: true,
  licenseStatus: "LICENSED",
  mcReviewStatus: "auto_published",
  fresh: true,
  publishable: false,
  stateCode: "CA",
  licenseType: "RCFE",
  name: "Pasadena Villa",
  inspectionCount: 1,
};
assert.equal(valueRulePasses({ ...complete, phone: null }), false);
assert.equal(valueRulePasses({ ...complete, reportOrDeficiency: false }), false);
assert.equal(valueRulePasses({ ...complete, latitude: null }), false);
assert.equal(valueRulePasses({ ...complete, street: "  " }), false);
assert.equal(valueRulePasses({ ...complete, freshVisit: false }), false);
assert.equal(valueRulePasses(complete), true);
assert.equal(eligibleUnderNewGate({ ...mc, passesValue: valueRulePasses({ ...complete, phone: " " }) }), false);
assert.equal(eligibleUnderNewGate({ ...mc, passesValue: valueRulePasses({ ...complete, reportOrDeficiency: false }) }), false);
assert.equal(eligibleUnderNewGate({ ...mc, passesValue: valueRulePasses({ ...complete, longitude: null }) }), false);
assert.equal(eligibleUnderNewGate({ ...mc, passesValue: valueRulePasses({ ...complete, street: "" }) }), false);
assert.equal(eligibleUnderNewGate({ ...mc, fresh: false, passesValue: valueRulePasses(complete) }), false);
assert.equal(eligibleUnderNewGate({ ...mc, passesValue: valueRulePasses({ ...complete, freshVisit: false }) }), false);
assert.equal(eligibleUnderNewGate({ ...mc, passesValue: valueRulePasses(complete) }), true);
assert.equal(
  eligibleUnderNewGate({ ...mc, publishable: true, passesValue: valueRulePasses({ ...complete, phone: null }) }),
  true,
);
assert.equal(sql.includes("COALESCE(serves_memory_care, false)"), false);
assert.equal(eligibleUnderNewGate({ ...live, inspectionCount: 0 }), true);
assert.equal(eligibleUnderNewGate({ ...live, inspectionCount: 1 }), false);
assert.equal(eligibleUnderNewGate({ ...live, publishable: false, inspectionCount: 0 }), false);
assert.equal(
  eligibleUnderNewGate({ ...live, licenseStatus: "CLOSED", inspectionCount: 0 }),
  false,
);
assert.ok(python.includes(ANY_INSPECTION_EXISTS_SQL));
assert.equal(
  ANY_INSPECTION_EXISTS_SQL,
  "EXISTS (SELECT 1 FROM inspections any_inspection WHERE any_inspection.facility_id = facilities.id)",
);
assert.equal(ANY_INSPECTION_EXISTS_SQL.includes("inspection_date"), false);
assert.ok(migration.split(ANY_INSPECTION_EXISTS_SQL).length - 1 >= 3);
assert.equal(hasAnyInspection(0), false);
assert.equal(hasAnyInspection(1), true);
assert.equal(hasAnyInspection(null), false);
assert.throws(
  () => inspectionCountFromQuery({ count: 0, error: { message: "canceling statement due to statement timeout" } }),
  /statement timeout/,
);

const inspected = [
  { id: "a", inspectionCount: 1, severity: 1 },
  { id: "b", inspectionCount: 2, severity: 3 },
  { id: "c", inspectionCount: 4, severity: 5 },
];
const withEmpty = [...inspected, { id: "empty", inspectionCount: 0, severity: 0 }];
const withoutEmpty = cohortSeverityStats(inspected);
const includingEmpty = cohortSeverityStats(withEmpty);
assert.equal(includingEmpty.n, withoutEmpty.n);
assert.equal(includingEmpty.median, withoutEmpty.median);
assert.deepEqual(includingEmpty.percentileById, withoutEmpty.percentileById);
assert.equal(includingEmpty.ids.includes("empty"), false);
assert.equal(withoutEmpty.n, 3);
assert.equal(withoutEmpty.median, 3);

console.log("test_allowlist_parity: ok");
