/**
 * Why this exists:
 * "24 older inspections from 2021" was wrong when those visits also
 * happened in 2022 and 2023. One year stays "from 2021". A span says
 * "from 2021 to 2023". One inspection takes "is". A count of zero
 * shows nothing. Dates inside the profile window are not part of the span.
 *
 * Run: npm run test:older-inspection-note
 */
import assert from "node:assert/strict";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { FullHistoryWaitlist } from "../src/components/facility/profile/FullHistoryWaitlist.tsx";
import {
  hiddenVisitYearSpan,
  olderInspectionsHiddenNote,
} from "../src/lib/facility/olderInspectionNote.ts";

function footnote(count: number, oldestYear: number, newestYear: number): string {
  return renderToStaticMarkup(
    createElement(FullHistoryWaitlist, {
      facilityId: "home",
      facilityName: "Example Home",
      stateCode: "OR",
      hiddenCount: count,
      oldestYear,
      newestYear,
    }),
  ).replace(/<[^>]+>/g, "");
}

const oneSpan = hiddenVisitYearSpan(["2022-06-01"]);
assert.deepEqual(oneSpan, { oldest: 2022, newest: 2022 });
const one = olderInspectionsHiddenNote(1, oneSpan!.oldest, oneSpan!.newest);
assert.ok(one);
assert.equal(one.text, "1 older inspection from 2022 is not shown above.");
assert.match(footnote(1, 2022, 2022), /1 older inspection from 2022 is not shown above\./);
assert.doesNotMatch(footnote(1, 2022, 2022), /are not shown above/);

const nineDates = Array.from({ length: 9 }, (_, i) => `2021-${String(i + 1).padStart(2, "0")}-02`);
const nineSpan = hiddenVisitYearSpan(nineDates);
assert.deepEqual(nineSpan, { oldest: 2021, newest: 2021 });
const nine = olderInspectionsHiddenNote(9, nineSpan!.oldest, nineSpan!.newest);
assert.ok(nine);
assert.equal(nine.text, "9 older inspections from 2021 are not shown above.");
assert.match(footnote(9, 2021, 2021), /9 older inspections from 2021 are not shown above\./);

const rangeSpan = hiddenVisitYearSpan(
  ["2021-04-01", "2022-01-15", "2023-11-01", "2025-03-01", "2024-06-01"],
  "2024-01-01",
);
assert.deepEqual(rangeSpan, { oldest: 2021, newest: 2023 });
const range = olderInspectionsHiddenNote(24, rangeSpan!.oldest, rangeSpan!.newest);
assert.ok(range);
assert.equal(range.text, "24 older inspections from 2021 to 2023 are not shown above.");
assert.match(footnote(24, 2021, 2023), /24 older inspections from 2021 to 2023 are not shown above\./);

assert.equal(olderInspectionsHiddenNote(0, 2021, 2021), null);
assert.equal(footnote(0, 2021, 2023), "");

console.log("older inspection note: ok");
