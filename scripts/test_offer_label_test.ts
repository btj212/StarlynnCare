/**
 * Why this exists:
 * The records offer label is an A/B test (offers.ts, started 2026-12-13).
 * Recordings suggested visitors expected the record on the spot and closed
 * the email form. "email" arm says "Email me the full record"; "control"
 * keeps "Get the full record". The test is only readable if each facility
 * always gets the same arm (signups are mapped back by facility_id), the
 * split is near even, and only the label changes, never the offer itself.
 * The in-page link to the record must not reuse "Full record", or the two
 * arms still share the confusion being tested.
 *
 * Run: npm run test:offer-label
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { assignOffer, getOfferById, offerLabelArm } from "../src/lib/facility/offers.ts";

const id = (i: number) => {
  const h = createHash("sha1").update(String(i)).digest("hex");
  return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20, 32)}`;
};

// Stable: the same facility always lands in the same arm.
for (let i = 0; i < 50; i++) assert.equal(offerLabelArm(id(i)), offerLabelArm(id(i)));

// Near-even split over 4,000 UUID-shaped ids.
const n = 4000;
let email = 0;
for (let i = 0; i < n; i++) if (offerLabelArm(id(i)) === "email") email++;
assert.ok(email / n > 0.46 && email / n < 0.54, `email share ${email / n}`);

// Only the labels differ between arms.
const base = getOfferById("records");
let e = id(0), c = id(0);
for (let i = 0; i < 100; i++) { if (offerLabelArm(id(i)) === "email") e = id(i); else c = id(i); }
const eo = assignOffer(e), co = assignOffer(c);
assert.equal(eo.labelArm, "email");
assert.equal(co.labelArm, "control");
assert.equal(eo.ctaLabel, "Email me the full record →");
assert.equal(co.ctaLabel, base.ctaLabel);
for (const k of ["id", "eyebrow", "headline", "sub", "kind", "journeyStage"] as const) {
  assert.equal(eo[k], base[k], `${k} is the same in both arms`);
  assert.equal(co[k], base[k]);
}

// The arm is tagged in Clarity, and the in-page links no longer say "Full record".
assert.match(readFileSync("src/components/facility/offer/FacilityOfferProvider.tsx", "utf8"), /setOfferLabelArm\(offer\.labelArm\)/);
assert.match(readFileSync("src/components/facility/profile/FacilitySubNav.tsx", "utf8"), /href: "#full-record", label: "Inspection history"/);
assert.match(readFileSync("src/app/[state]/[city]/[facility]/inspections/page.tsx", "utf8"), /label="Inspection history"/);

for (const f of ["src/components/facility/profile/FacilityRecord.tsx", "src/components/facility/profile/FacilityFullInspections.tsx"]) {
  assert.doesNotMatch(readFileSync(f, "utf8"), /full record page/, `${f}: the link to the reports page is "inspection history"`);
}

console.log(`test_offer_label_test: ok (email share ${(email / n).toFixed(3)})`);
