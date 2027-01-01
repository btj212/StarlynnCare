/**
 * ZIP search must resolve from facilities.zip, not a Bay Area table.
 *
 * Why this matters: 92868 (Orange, CA) and 85374 (Surprise, AZ) used to
 * return "not covered yet" because COVERED_ZIPS only listed 116 Bay Area
 * codes. Families in every other covered city could type a city name but
 * not a ZIP. The "not covered" link also always sent them to California.
 *
 * Run: npx tsx scripts/test_zip_lookup.ts
 */
import assert from "node:assert/strict";
import {
  normalizeZip,
  pickCityHub,
  zipLookupResult,
  zipPrefixToState,
} from "../src/lib/search/zipLookup";

assert.equal(normalizeZip("92868"), "92868");
assert.equal(normalizeZip("92868-1234"), "92868");
assert.equal(normalizeZip("abc"), null);

const orange = pickCityHub([
  { city_slug: "orange", state_code: "CA" },
  { city_slug: "orange", state_code: "CA" },
  { city_slug: "anaheim", state_code: "CA" },
]);
assert.deepEqual(orange, { stateCode: "CA", citySlug: "orange" });

const houston = pickCityHub([{ city_slug: "houston", state_code: "TX" }]);
assert.deepEqual(houston, { stateCode: "TX", citySlug: "houston" });

assert.equal(zipPrefixToState("92868"), "CA");
assert.equal(zipPrefixToState("85374"), "AZ");
assert.equal(zipPrefixToState("75001"), "TX");

const covered = zipLookupResult({
  hub: { stateCode: "CA", citySlug: "orange" },
  fallbackStateCode: "CA",
});
assert.equal(covered.covered, true);
if (covered.covered) {
  assert.equal(covered.path, "/california/orange");
}

const uncoveredAz = zipLookupResult({ hub: null, fallbackStateCode: "AZ" });
assert.equal(uncoveredAz.covered, false);
assert.equal(uncoveredAz.stateName, "Arizona");
assert.equal(uncoveredAz.stateSlug, "arizona");

console.log("zip lookup: ok");
