/**
 * Why this exists:
 * Every facility page rendered "Show NaN older visits". The visible-visit
 * cap was imported from a client component, so the server subtracted a
 * value that was not a number. A missing head count must use the loaded
 * visits that are not shown, and a count of zero must hide the control.
 *
 * Run: npm run test:older-visits
 */
import assert from "node:assert/strict";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { OlderVisits } from "../src/components/facility/profile/OlderVisits.tsx";
import {
  listedOlderVisits,
  olderVisitCount,
  olderVisitToggleLabel,
} from "../src/lib/facility/olderVisits.ts";

function toggle(count: number): string {
  return renderToStaticMarkup(createElement(OlderVisits, { count }, createElement("p", null, "older-row")));
}

const five = olderVisitCount(30, 25, 0);
assert.equal(five, 5);
assert.equal(olderVisitToggleLabel(five), "Show 5 older visits");
assert.equal(olderVisitToggleLabel(1), "Show 1 older visit");
assert.match(toggle(five), /Show 5 older visits/);
assert.doesNotMatch(toggle(five), /NaN|undefined/);
assert.doesNotMatch(toggle(five), /older-row/);

const loaded = listedOlderVisits(Array.from({ length: 30 }, (_, i) => i));
assert.equal(loaded.shown.length, 25);
assert.equal(loaded.older.length, 5);
assert.equal(loaded.count, 5);

const fallback = olderVisitCount(undefined, 25, 4);
assert.equal(fallback, 4);
assert.equal(Number.isNaN(fallback), false);
assert.equal(olderVisitToggleLabel(fallback), "Show 4 older visits");
assert.doesNotMatch(toggle(fallback), /NaN|undefined/);
assert.equal(olderVisitCount(Number.NaN, 25, 4), 4);
assert.equal(toggle(Number.NaN), "");

assert.equal(olderVisitCount(25, 25, 6), 0);
assert.equal(olderVisitToggleLabel(0), null);
assert.equal(toggle(0), "");

assert.equal(olderVisitCount(10, 25, 8), 0);
assert.equal(olderVisitToggleLabel(olderVisitCount(10, 25, 8)), null);
assert.equal(toggle(olderVisitCount(10, 25, 8)), "");

const ten = listedOlderVisits(Array.from({ length: 10 }, (_, i) => i));
assert.equal(ten.shown.length, 10);
assert.equal(ten.count, 0);
assert.equal(toggle(ten.count), "");

assert.equal(olderVisitCount(undefined, undefined, undefined), 0);
assert.equal(olderVisitToggleLabel(undefined), null);
assert.equal(olderVisitCount(undefined, undefined, -3), 0);
assert.equal(olderVisitCount(30.9, 25.2, 0), 5);

console.log("older visits: ok");
