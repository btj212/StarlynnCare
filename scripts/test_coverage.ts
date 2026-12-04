import assert from "node:assert/strict";
import {
  classifyCoverage,
  coverageFaqAnswer,
  heroStateLine,
} from "../src/lib/coverage.ts";
import { buildNationalFaqs } from "../src/lib/content/stateFaqs.ts";

const coverage = classifyCoverage([
  { stateCode: "CA", facilityCount: 1200 },
  { stateCode: "OR", facilityCount: 400 },
  { stateCode: "WA", facilityCount: 300 },
  { stateCode: "MN", facilityCount: 200 },
  { stateCode: "UT", facilityCount: 150 },
  { stateCode: "IL", facilityCount: 180 },
  { stateCode: "PA", facilityCount: 220 },
  { stateCode: "AZ", facilityCount: 500 },
  { stateCode: "MO", facilityCount: 250 },
  { stateCode: "TX", facilityCount: 1 },
  { stateCode: "CO", facilityCount: 71 },
]);

// Texas is in HIDDEN_STATE_CODES, so a supplied TX count is not a public state.
assert.equal(coverage.indexedStateCount, 10);
assert.equal(coverage.liveStateCount, 9);
assert.equal(coverage.pilot.map((s) => s.code).join(","), "CO");
assert.equal(heroStateLine(coverage).includes("TX"), false);
assert.match(heroStateLine(coverage), /Pilot: CO \(71\)/);
assert.equal(coverageFaqAnswer(coverage).includes("Texas"), false);
assert.match(coverageFaqAnswer(coverage), /Colorado \(71 homes\)/);

const faqs = buildNationalFaqs(coverage);
const which = faqs.find((f) => f.q === "Which states do you cover?");
assert.ok(which);
assert.match(which.a, /California/);
assert.equal(which.a.includes("Texas"), false);
assert.match(which.a, /Colorado/);
assert.equal(which.a.includes("only California"), false);

console.log("coverage checks passed");
