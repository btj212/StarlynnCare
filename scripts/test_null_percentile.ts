/**
 * Why this test exists:
 * A peer figure with no spread, or fewer than two peers, is null. Printing
 * that null as a number, a badge, or the words "null" / "undefined" would
 * look like a score. The neutral line is the whole claim. A real figure
 * stays a measured value and is not turned into a place in line. A letter
 * exists only when the letter and the composite are both real, and the
 * rendered text still leaves the badge off the page.
 *
 * Run: npm run test:null-percentile
 */
import assert from "node:assert/strict";
import {
  NO_PEER_COMPARISON,
  cardScoreLines,
  metricCellDisplay,
  peerPercentileNote,
  renderedScoreText,
  visibleGradeLetter,
} from "../src/lib/facility/peerScore";

const BANNED = /NaN|\bnull\b|\bundefined\b|top-rated|clean record|0 citations|does not offer memory care|Top \d+%/i;

assert.equal(peerPercentileNote(null), NO_PEER_COMPARISON);
assert.equal(peerPercentileNote(undefined), NO_PEER_COMPARISON);
assert.equal(peerPercentileNote(Number.NaN), NO_PEER_COMPARISON);
assert.equal(peerPercentileNote(42), null);

assert.equal(visibleGradeLetter(null, 72), null);
assert.equal(visibleGradeLetter("B", null), null);
assert.equal(visibleGradeLetter(undefined, undefined), null);
assert.equal(visibleGradeLetter("B", Number.NaN), null);
assert.equal(visibleGradeLetter("B", 72), "B");
assert.equal(visibleGradeLetter("A−", 88), "A−");

const hidden = metricCellDisplay({
  label: "Repeat share",
  value: 0,
  peerMedian: 0,
  caption: "repeat deficiencies as a share of total · peer median",
  percentile: null,
});
assert.equal(hidden.note, NO_PEER_COMPARISON);
assert.equal(hidden.value, "0.00");
assert.equal(hidden.value?.includes("NaN"), false);

const missingValue = metricCellDisplay({
  label: "Frequency",
  value: null,
  peerMedian: null,
  caption: "deficiencies per inspection · peer median",
  percentile: null,
});
assert.equal(missingValue.value, null);
assert.equal(missingValue.note, NO_PEER_COMPARISON);

const normal = metricCellDisplay({
  label: "Severity",
  value: 1.25,
  peerMedian: 0.4,
  caption: "weighted citations per bed · peer median",
  percentile: 42,
});
assert.equal(normal.note, null);
assert.equal(normal.value, "1.25");
assert.equal(normal.caption, "weighted citations per bed · peer median 0.40");
assert.equal(normal.value?.includes("42"), false);

const card = cardScoreLines({
  lines: ["Weighted citations per bed: 1.25, against a similar-size peer median of 0.40 (DSHS, 36 months)"],
  percentiles: [80, null, 15],
});
// A missing percentile on one metric used to append a bare "No peer comparison"
// under lines that already compare the other figures. Drop that extra line
// when other comparison lines print; keep it only when nothing else is shown.
assert.equal(card.includes(NO_PEER_COMPARISON), false);

const emptyCard = cardScoreLines({
  lines: [],
  percentiles: [null],
});
assert.deepEqual(emptyCard, [NO_PEER_COMPARISON]);

const fullCard = cardScoreLines({
  lines: ["Weighted citations per bed: 1.25, against a similar-size peer median of 0.40 (DSHS, 36 months)"],
  percentiles: [80, 20, 15],
});
assert.equal(fullCard.includes(NO_PEER_COMPARISON), false);

const shown = renderedScoreText({
  cells: [hidden, normal],
  cardLines: card,
  grade: null,
  composite: null,
});
assert.match(shown, /No peer comparison/);
assert.doesNotMatch(shown, BANNED);
assert.equal(shown.includes("B"), false);

const graded = renderedScoreText({
  cells: [normal],
  cardLines: fullCard,
  grade: "B",
  composite: 72,
});
assert.equal(visibleGradeLetter("B", 72), "B");
assert.doesNotMatch(graded, BANNED);
assert.equal(graded.includes("\nB"), false);
assert.equal(graded.endsWith("B"), false);

console.log("null percentile copy ok");
