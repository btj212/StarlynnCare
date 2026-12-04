/**
 * Why this scan exists:
 * City and county intros were shipping hardcoded facility counts and
 * supply comparisons ("largest market", "more facilities than", "93
 * facilities"). A family can read that as a ranking. Geography can stay.
 * A digit followed by facilities or homes, or a supply superlative, fails.
 *
 * Run: npx tsx scripts/test_city_intro_supply.ts
 */
import assert from "node:assert/strict";
import { cityIntroTexts, countyIntroTexts } from "../src/lib/content/cityIntros.ts";

const SUPPLY = [
  /\d[\d,]*\s+(?:[\w'"’-]+\s+){0,5}(?:facilities|homes)\b/i,
  /\bmore than\b/i,
  /\bfewer than\b/i,
  /\b(?:more|fewer)\s+(?:[\w'"’-]+\s+){0,5}than\b/i,
  /\blargest\b/i,
  /\bhighest\b/i,
  /\bleading\b/i,
  /\btop\b/i,
  /\bmost\b/i,
];

export function supplyHits(text: string): string[] {
  return SUPPLY.filter((pattern) => pattern.test(text)).map((pattern) => pattern.source);
}

const POSITIVE = [
  "Ninety-two of the 93 indexed facilities carry a deficiency.",
  "Spokane Valley offers more facilities than downtown Spokane.",
  "Houston is one of the largest memory care markets in Texas.",
  "Albany has fewer licensed footprints than neighboring cities.",
  "The county has the highest concentration of facilities.",
  "A leading operator serves the city.",
  "These are the top homes in the county.",
  "Inspection data matters more than any single survey.",
];
const NEGATIVE = [
  "Albany sits between Berkeley and El Cerrito.",
  "Erie sits in northwestern Pennsylvania.",
  "Houston is a sprawling metro where commute time shapes which homes a family can visit.",
  "Read the inspection record across years, not a single annual survey.",
  "Personal care and assisted living inspection records are published by PA DHS OLTL.",
];

for (const text of POSITIVE) {
  assert.ok(supplyHits(text).length > 0, `expected a hit: ${text}`);
}
for (const text of NEGATIVE) {
  assert.deepEqual(supplyHits(text), [], `expected plain geography: ${text}`);
}

const live = [...cityIntroTexts(), ...countyIntroTexts()];
const failures = live.filter((text) => supplyHits(text).length > 0);
assert.deepEqual(
  failures,
  [],
  failures.map((text) => text.slice(0, 180)).join("\n"),
);
console.log(`test_city_intro_supply: ok (${live.length} intros)`);
