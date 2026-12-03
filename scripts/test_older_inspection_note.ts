/**
 * Why this exists:
 * The footnote said "1 older inspection from 2022 are not shown above."
 * One inspection takes "is". More than one keeps "are". A count of zero
 * shows nothing. The full-record page uses this same sentence.
 *
 * Run: npm run test:older-inspection-note
 */
import assert from "node:assert/strict";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { FullHistoryWaitlist } from "../src/components/facility/profile/FullHistoryWaitlist.tsx";
import { olderInspectionsHiddenNote } from "../src/lib/facility/olderInspectionNote.ts";

function footnote(count: number, year: number): string {
  return renderToStaticMarkup(
    createElement(FullHistoryWaitlist, {
      facilityId: "home",
      facilityName: "Example Home",
      stateCode: "OR",
      hiddenCount: count,
      oldestYear: year,
    }),
  ).replace(/<[^>]+>/g, "");
}

const one = olderInspectionsHiddenNote(1, 2022);
assert.ok(one);
assert.equal(one.text, "1 older inspection from 2022 is not shown above.");
assert.match(footnote(1, 2022), /1 older inspection from 2022 is not shown above\./);
assert.doesNotMatch(footnote(1, 2022), /are not shown above/);

const nine = olderInspectionsHiddenNote(9, 2021);
assert.ok(nine);
assert.equal(nine.text, "9 older inspections from 2021 are not shown above.");
assert.match(footnote(9, 2021), /9 older inspections from 2021 are not shown above\./);

assert.equal(olderInspectionsHiddenNote(0, 2021), null);
assert.equal(footnote(0, 2021), "");

console.log("older inspection note: ok");
