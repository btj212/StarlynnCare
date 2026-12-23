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
import { memoryCareCardChip } from "../src/lib/city-hub/hubListFacility";
import {
  CA_ACCEPTS_DEMENTIA_CHIP,
  CONFIRMED_ACCEPTS_CHIP,
  memoryCareBasis,
} from "../src/lib/facility/memoryCareBasis";
import { listCareChip, listedInMemoryCareGroup } from "../src/lib/city-hub/careSetting";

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

// 2. Launch states and the minimum. Colorado has no regulator memory care
// record (CDPHE publishes no roster), so it has no list. Illinois joined when
// its name-only labels were dropped. AZ, WA, PA and TX keep the clause off
// their hubs.
for (const code of ["CA", "MN", "MO", "UT", "OR", "IL"]) assert.equal(memoryCareListEnabled(code), true, code);
for (const code of ["CO", "AZ", "WA", "PA", "TX"]) assert.equal(memoryCareListEnabled(code), false, code);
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
  "Minnesota Licensing Inspection Reports | MDH Lookup",
);
assert.equal(
  buildStateHubTitle("Illinois", "IDPH", "IL", true),
  "Illinois Memory Care Licensing Inspection Reports | IDPH",
);
assert.doesNotMatch(buildStateHubTitle("Oregon", "OR DHS", "OR"), /memory care/i);
assert.equal(buildStateMemoryCareTitle("Minnesota", "MDH"), "Minnesota Memory Care Licensing Inspection Reports | MDH");

// 4. One count everywhere on the page.
const title = memoryCareListTitle("Camarillo", "CA", 3);
assert.ok(title.length <= 60, title);
assert.match(title, /^Memory Care in Camarillo, CA/);
assert.match(title, /3 Homes/);
assert.equal(memoryCareListH1("Camarillo", 3), "Memory care in Camarillo: state licensing inspection records for 3 homes");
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

// 6. One rule (MEMORY.md 2026-12-15). A card says memory care only when the
// home carries the label, so the hub's lead text, its title and its cards
// count the same homes (Camarillo said 3 in the title and 17 in the lede).
{
  assert.equal(memoryCareCardChip({ serves_memory_care: false }, "CA", "Memory care"), null);
  assert.equal(memoryCareCardChip({ serves_memory_care: true }, "CA", null), "Memory care");
  assert.equal(memoryCareCardChip({ serves_memory_care: true }, "PA", "Special care"), "Special care");
  assert.equal(memoryCareCardChip({ serves_memory_care: true }, "WA", null), null);
  assert.equal(memoryCareCardChip({ serves_memory_care: false }, "WA", CONFIRMED_ACCEPTS_CHIP), CONFIRMED_ACCEPTS_CHIP);
  // California client type 983 accepts residents with dementia. It is a state
  // record, not a memory care designation, so it is never memory care.
  const ca983 = memoryCareBasis({
    state_code: "CA",
    ca_cdss_client_served: ["983 - RCFE / DEMENTIA"],
  } as Parameters<typeof memoryCareBasis>[0]);
  assert.notEqual(ca983.kind, "memory-care");
  assert.match(ca983.label, /not a memory care designation/);

  // 7. A 983 card still tells families the home accepts dementia, without
  // calling it memory care or counting it in the memory care section.
  const chip983 = listCareChip({ stateCode: "CA", basis: ca983 });
  assert.equal(chip983, CA_ACCEPTS_DEMENTIA_CHIP);
  assert.doesNotMatch(chip983 ?? "", /memory care/i);
  assert.equal(memoryCareCardChip({ serves_memory_care: false }, "CA", chip983), CA_ACCEPTS_DEMENTIA_CHIP);
  // A labeled 983 home shows the stronger claim.
  assert.equal(memoryCareCardChip({ serves_memory_care: true }, "CA", chip983), "Memory care");
  assert.equal(
    listedInMemoryCareGroup({
      stateSlug: "california",
      careChip: CA_ACCEPTS_DEMENTIA_CHIP,
      servesMemoryCare: false,
      memoryCareDisclosureFiled: false,
    }),
    false,
    "a 983 home must not count in the memory care section",
  );
  // Same 983 wording outside California gets no chip.
  assert.equal(listCareChip({ stateCode: "OR", basis: ca983 }), null);
}

console.log("memory care list: ok");
