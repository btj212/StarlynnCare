/**
 * Round-two fixes from the Dec 4 2026 live spot check.
 *
 * Each case below matches a bug seen on starlynncare.com after PR #302.
 * Every case runs and reports, so one run shows the whole list.
 *
 * Run: npx tsx scripts/test_round2_fixes.ts
 */
import assert from "node:assert/strict";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { HomeSampleFacilityCard } from "../src/components/home/HomeSampleFacilityCard.tsx";
import { listedInMemoryCareGroup } from "../src/lib/city-hub/careSetting.ts";
import { buildFacilityDescription } from "../src/lib/seo/meta.ts";

const failures: string[] = [];
function check(name: string, fn: () => void): void {
  try {
    fn();
    console.log(`  PASS  ${name}`);
  } catch (err) {
    const message = err instanceof Error ? err.message : String(err);
    failures.push(name);
    console.log(`  FAIL  ${name}\n        ${message}`);
  }
}

// 1. Search snippet repeats the date with a capital mid-sentence.
// Live (Mission Viejo Care Cottages 2): "9 citations in the last 3 years; Last
// citation Nov 12, 2025, last inspected November 12, 2025 (CDSS)."
// citationRecordPhrase adds "; Last citation <date>" and the snippet then adds
// ", last inspected <date>".
check("snippet: one clean sentence, no repeated date", () => {
  const desc = buildFacilityDescription({
    name: "Mission Viejo Care Cottages 2",
    stateName: "California",
    city: "Mission Viejo",
    stateCode: "CA",
    agency: "CDSS",
    citationCount: 9,
    inspectionCount: 3,
    reviewCount: 0,
    olderCitation: true,
    lastCitationDate: "2025-11-12",
    lastInspected: "November 12, 2025",
  } as Parameters<typeof buildFacilityDescription>[0]);
  assert.doesNotMatch(desc, /; Last citation/, `got: ${desc}`);
  assert.doesNotMatch(desc, /[,;] [A-Z][a-z]+ (?:citation|inspected)/, `capital mid-sentence: ${desc}`);
  const dates = desc.match(/Nov(?:ember)? 12, 2025/g) ?? [];
  assert.ok(dates.length <= 1, `the same date prints ${dates.length} times: ${desc}`);
});

// 2. City pages use two different memory-care tests. The section split and the
// intro count use the row flags; the card tag uses the recorded basis
// (listCareChip). Orange, CA: intro says "4 with memory care" while 19 cards on
// the first screen carry the tag, and Citrus Hills (95 beds, tagged) sits in
// "Other licensed" instead of the 50+ bed group. When a card has been given its
// chip, the chip should decide the group, as Arizona and Washington already do.
check("city hub: an untagged California card is not in the memory-care group", () => {
  assert.equal(
    listedInMemoryCareGroup({
      stateSlug: "california",
      careChip: null,
      servesMemoryCare: true,
      memoryCareDisclosureFiled: false,
    }),
    false,
  );
});
check("city hub: a tagged California card is in the memory-care group", () => {
  assert.equal(
    listedInMemoryCareGroup({
      stateSlug: "california",
      careChip: "Memory care",
      servesMemoryCare: false,
      memoryCareDisclosureFiled: false,
    }),
    true,
  );
});
check("city hub: callers with no chip keep the row-flag rule", () => {
  // test_mc_cohorts.ts relies on this. Only an explicit chip (string or null) changes the rule.
  assert.equal(
    listedInMemoryCareGroup({
      stateSlug: "california",
      servesMemoryCare: true,
      memoryCareDisclosureFiled: false,
    }),
    true,
  );
});

// 3. The homepage sample card prints the raw roster name and city.
// Live: "Arbors at Centennial Pointe, the", "RIVARIA EL CAMINO", "FARMINGTON, MO".
// The profile page formats the same name as "The Arbors at Centennial Pointe".
check("homepage card: name and city are formatted like the profile", () => {
  const html = renderToStaticMarkup(
    createElement(HomeSampleFacilityCard, {
      facility: {
        id: "test",
        name: "ARBORS AT CENTENNIAL POINTE, THE",
        city: "SPRINGFIELD",
        state_code: "IL",
        slug: "arbors-at-centennial-pointe-the-5105132",
        city_slug: "springfield",
        license_number: "05105132",
        beds: null,
        care_category: "alf_general",
        severityValue: null,
        severityPeerMedian: null,
        repeatsValue: 0,
        repeatsPeerMedian: 0,
        frequencyValue: 5,
        frequencyPeerMedian: 1.75,
        peerFigureMissing: true,
      } as Parameters<typeof HomeSampleFacilityCard>[0]["facility"],
    }),
  );
  assert.match(html, /The Arbors at Centennial Pointe/, "name is not formatted");
  assert.doesNotMatch(html, /SPRINGFIELD/, "city prints in capitals");
});

console.log(
  failures.length
    ? `\n${failures.length} round-two check(s) failed`
    : "\nround-two checks passed",
);
if (failures.length) process.exit(1);
