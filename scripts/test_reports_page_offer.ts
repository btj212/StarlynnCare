/**
 * Why this exists:
 * Reports pages (`/inspections`) earned 463 of 781 Google clicks in the 28
 * days to 2026-12-12. In Clarity, 979 sessions started there and only 14%
 * reached the records offer, which lived on the profile. The ones who did
 * reach it converted at 12.8%, against 2.8% site-wide. So the reports page
 * carries the same records offer as the profile.
 *
 * Clarity also showed the visit heading as the most-tapped thing on those
 * pages that is not a link (32 of 144 dead clicks). When the state publishes
 * a report for the visit, the heading opens it.
 *
 * Run: npm run test:reports-offer
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { AppRouterContext } from "next/dist/shared/lib/app-router-context.shared-runtime";
import { VisitHeading } from "../src/components/facility/profile/inspectionBlocks.tsx";
import { FacilityRecordOfferButton } from "../src/components/facility/profile/FacilityHero.tsx";
import { FacilityOfferProvider } from "../src/components/facility/offer/FacilityOfferProvider.tsx";
import { assignOffer } from "../src/lib/facility/offers.ts";
import { getStateProfileConfig } from "../src/lib/states/profileConfig.ts";
import type { InspectionRow } from "../src/lib/facility/loadFacilityProfile.ts";

const cfg = getStateProfileConfig("WA");
function visit(extra: Partial<InspectionRow>): InspectionRow {
  return {
    id: "v1",
    inspection_date: "2026-05-14",
    inspection_type: "Complaint Investigation",
    is_complaint: true,
    raw_data: {},
    source_agency: null,
    source_url: null,
    ...extra,
  } as InspectionRow;
}

// The heading opens the state's report when one exists, in a new tab.
const linked = renderToStaticMarkup(
  createElement(VisitHeading, {
    insp: visit({ source_url: "https://example.wa.gov/report/123.pdf" }),
    findingCount: 2,
    stateCode: "WA",
    cfg,
  }),
);
assert.match(linked, /<h2[^>]*><a href="https:\/\/example\.wa\.gov\/report\/123\.pdf" target="_blank" rel="noopener noreferrer"/);
assert.match(linked, /2 findings/);
assert.match(linked, /opens the official .* report/, "screen readers hear where the link goes");

// Without a published report, the heading stays plain text: no invented link.
const plain = renderToStaticMarkup(
  createElement(VisitHeading, { insp: visit({ source_url: null }), findingCount: 0, stateCode: "WA", cfg }),
);
assert.doesNotMatch(plain, /<a /);
assert.match(plain, /^<h2/);

// The offer button renders inside the provider and hides for a home with no inspection rows.
const router = { back() {}, forward() {}, refresh() {}, push() {}, replace() {}, prefetch() {} };
function button(inspectionRows: number | null): string {
  return renderToStaticMarkup(
    createElement(
      AppRouterContext.Provider,
      { value: router as never },
      createElement(
        FacilityOfferProvider,
        { offer: assignOffer("f1", "WA"), facilityId: "f1", facilityName: "Example Home", stateCode: "WA" },
        createElement(FacilityRecordOfferButton, { inspectionRows }),
      ),
    ),
  );
}
assert.match(button(4), /(?:Get|Email me) the full record/);
assert.doesNotMatch(button(0), /(?:Get|Email me) the full record/);

// The reports page uses the profile's offer, not a new one, and skips it when the record read failed.
const page = readFileSync("src/app/[state]/[city]/[facility]/inspections/page.tsx", "utf8");
assert.match(page, /const offer = assignOffer\(facility\.id, facility\.state_code\)/);
assert.match(page, /<FacilityOfferProvider\s+offer=\{offer\}/);
assert.match(page, /profile\.degraded \? null : \(\s*<div className="mt-6">\s*<FacilityRecordOfferButton/);
assert.match(page, /profile\.degraded \? null : \(\s*<FacilityOfferBar/);
assert.equal((page.match(/<VisitHeading/g) ?? []).length, 2, "both visit lists use the linked heading");

console.log("test_reports_page_offer: ok");
