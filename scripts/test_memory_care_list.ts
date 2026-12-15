/**
 * Why this exists:
 * StarlynnCare lists every licensed elder-care home. The memory care list
 * pages (/{state}/memory-care and /{state}/{place}/memory-care) list only
 * homes whose state record carries the memory care label. A family reads
 * "Memory care in Camarillo" as a promise about every home on the page, so an
 * unlabeled home on that page would be a false claim on a YMYL site.
 *
 * These checks fail if:
 * - an unlabeled home can reach a memory care list,
 * - a page can exist outside the launch states or under the 3-home minimum,
 * - the state hub keeps a "memory care" title while it lists unlabeled homes,
 * - the title, H1 and lede disagree on the count,
 * - a failed citation read prints "None of them has a citation".
 *
 * Run: npm run test:memory-care-list
 */
import assert from "node:assert/strict";
import {
  MEMORY_CARE_LIST_MIN_HOMES,
  isMemoryCareListHome,
  memoryCareListEnabled,
  memoryCareListPageExists,
  memoryCareListPath,
} from "../src/lib/city-hub/memoryCareList";
import { stateHubIsAllMemoryCare } from "../src/lib/city-hub/memoryCareCounts";
import {
  memoryCareListH1,
  memoryCareListLede,
  memoryCareListTitle,
} from "../src/lib/city-hub/copy";
import { buildStateHubTitle, buildStateMemoryCareTitle } from "../src/lib/seo/meta";

// 1. Only labeled homes. Another signal alone (a filed disclosure) is not enough.
const labeled = { serves_memory_care: true, memory_care_disclosure_filed: false };
assert.equal(isMemoryCareListHome("california", labeled), true);
assert.equal(
  isMemoryCareListHome("california", { serves_memory_care: false, memory_care_disclosure_filed: true }),
  false,
  "a home without serves_memory_care must never be on a memory care list",
);
assert.equal(isMemoryCareListHome("minnesota", { serves_memory_care: null, memory_care_disclosure_filed: false }), false);
assert.equal(
  isMemoryCareListHome("texas", { serves_memory_care: false, memory_care_disclosure_filed: false, tx_alzheimer_certified: true }),
  false,
);

// 2. Launch states and the minimum. Oregon joined after its label was fixed
// (2026-12-15); Illinois is all memory care already; AZ, WA, PA and TX keep
// the clause off their hubs.
for (const code of ["CA", "MN", "MO", "CO", "UT", "OR"]) assert.equal(memoryCareListEnabled(code), true, code);
for (const code of ["IL", "AZ", "WA", "PA", "TX"]) assert.equal(memoryCareListEnabled(code), false, code);
assert.equal(MEMORY_CARE_LIST_MIN_HOMES, 3);
assert.equal(memoryCareListPageExists("CA", 2), false, "a thin page 404s");
assert.equal(memoryCareListPageExists("CA", 3), true);
assert.equal(memoryCareListPageExists("WA", 50), false);
assert.equal(memoryCareListPath("california", "camarillo"), "/california/camarillo/memory-care");
assert.equal(memoryCareListPath("minnesota"), "/minnesota/memory-care");

// 3. The state hub says memory care only when every published home is labeled.
assert.equal(stateHubIsAllMemoryCare({ listed: 300, memoryCare: 300 }), true);
assert.equal(stateHubIsAllMemoryCare({ listed: 1402, memoryCare: 579 }), false);
assert.equal(stateHubIsAllMemoryCare(null), false, "a failed count must not claim memory care");
assert.equal(stateHubIsAllMemoryCare({ listed: 0, memoryCare: 0 }), false);
assert.equal(
  buildStateHubTitle("Minnesota", "MDH", "MN"),
  "Minnesota Care Home Inspection Reports | MDH Lookup",
);
assert.equal(
  buildStateHubTitle("Illinois", "IDPH", "IL", true),
  "Illinois Memory Care Inspection Reports | IDPH Lookup",
);
assert.doesNotMatch(buildStateHubTitle("Oregon", "OR DHS", "OR"), /memory care/i);
assert.equal(buildStateMemoryCareTitle("Minnesota", "MDH"), "Minnesota Memory Care Inspection Reports | MDH Lookup");

// 4. One count everywhere on the page.
const title = memoryCareListTitle("Camarillo", "CA", 3);
assert.ok(title.length <= 60, title);
assert.match(title, /^Memory Care in Camarillo, CA/);
assert.match(title, /3 Homes/);
assert.equal(memoryCareListH1("Camarillo", 3), "Memory care in Camarillo: state inspection records for 3 homes");
const lede = memoryCareListLede({ placeName: "Camarillo", n: 3, regulatorAbbr: "CDSS", withCitation: 2 });
assert.equal(lede, "3 homes in Camarillo have the memory care label on their CDSS record. 2 of them have a CDSS citation on file.");
assert.ok(memoryCareListTitle("Rancho Palos Verdes", "CA", 12).length <= 60);

// 5. A failed citation read leaves the sentence out. It never says zero.
const noRead = memoryCareListLede({ placeName: "Camarillo", n: 3, regulatorAbbr: "CDSS", withCitation: null });
assert.doesNotMatch(noRead, /citation/);
const zero = memoryCareListLede({ placeName: "Camarillo", n: 3, regulatorAbbr: "CDSS", withCitation: 0 });
assert.match(zero, /None of them has a CDSS citation on file\./);
assert.match(
  memoryCareListLede({ placeName: "Edina", n: 4, regulatorAbbr: "MDH", withCitation: 1 }),
  /1 of them has an MDH citation on file\./,
);

for (const s of [title, lede, noRead, zero, buildStateHubTitle("Minnesota", "MDH", "MN")]) {
  assert.doesNotMatch(s, /—/, `no em dash: ${s}`);
}

console.log("memory care list: ok");
