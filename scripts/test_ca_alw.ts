/**
 * Why this exists:
 * The Medi-Cal library page ranks for "medi-cal assisted living facilities"
 * and "assisted living facilities that accept medi-cal", but no page said
 * which homes take the waiver. DHCS publishes its Assisted Living Waiver
 * list, and a matched California home now carries a badge and a FAQ answer
 * that name DHCS and the list date.
 *
 * A home not on the list, or not matched, says nothing. An unmatched home
 * may still take the waiver, so absence must never read as "no". A badge
 * outside California would be invented.
 *
 * Run: npm run test:ca-alw
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  CA_ALW_SOURCE_URL,
  caAlwBadgeTitle,
  caAlwFaqPair,
  caAlwListed,
  caAlwListedOn,
} from "../src/lib/facility/caAlw.ts";
import { buildFacilityFaqPairs, type FacilityFaqInput } from "../src/lib/seo/schema.ts";

assert.equal(caAlwListedOn("2026-03-03"), "March 3, 2026");
assert.equal(caAlwListedOn("not a date"), null);

assert.equal(caAlwListed("CA", "2026-03-03"), true);
assert.equal(caAlwListed("CA", null), false, "unmatched homes get no badge");
assert.equal(caAlwListed("OR", "2026-03-03"), false, "the DHCS list covers California only");

assert.match(caAlwBadgeTitle("2026-03-03"), /DHCS lists this home .*March 3, 2026/);
assert.match(CA_ALW_SOURCE_URL, /^https:\/\/www\.dhcs\.ca\.gov\//, "the badge links to the regulator's own list");

const yes = caAlwFaqPair({ name: "Example Home", stateCode: "CA", listedAsOf: "2026-03-03" });
assert.ok(yes);
assert.match(yes.a, /^Yes\. The California Department of Health Care Services lists Example Home/);
assert.match(yes.a, /not room and board/, "the answer says what the waiver does not pay");
assert.equal(caAlwFaqPair({ name: "Example Home", stateCode: "CA", listedAsOf: null }), null, "never a no");

const base: FacilityFaqInput = {
  facilityName: "Example Home",
  stateName: "California",
  stateCode: "CA",
  pageUrl: "https://www.starlynncare.com/california/oakland/example-home-1",
  inspectionCount: 3,
  deficiencyCount: 0,
  countsCoverThreeYears: true,
  lastInspectionDate: "2026-05-01",
  lastInspectionType: "Annual",
  lastInspectionIsComplaint: false,
  seriousFindings: [],
  memoryCareLabel: "memory care",
  licenseNumber: "1",
  licenseUrl: null,
  regulatorName: "the California Department of Social Services",
  regulatorAbbr: "CDSS",
};
const asked = (input: FacilityFaqInput) =>
  buildFacilityFaqPairs(input).some((pair) => /Assisted Living Waiver/.test(pair.q));
assert.equal(asked({ ...base, caAlwListedAsOf: "2026-03-03" }), true, "a listed home's FAQ asks it");
assert.equal(asked({ ...base, caAlwListedAsOf: null }), false);

// The hero shows the badge from the same helper, and the loader selects the column.
const hero = readFileSync("src/components/facility/profile/FacilityHero.tsx", "utf8");
assert.match(hero, /caAlwListed\(facility\.state_code, facility\.ca_alw_listed_as_of\)/);
assert.match(hero, /href=\{CA_ALW_SOURCE_URL\}/);
const loader = readFileSync("src/lib/facility/loadFacilityProfile.ts", "utf8");
assert.match(loader, /or_accepts_medicaid, ca_alw_listed_as_of,/);
assert.match(loader, /caAlwListedAsOf: facility\.ca_alw_listed_as_of/);

console.log("test_ca_alw: ok");
