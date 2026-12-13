/**
 * A home with zero inspection rows does not link to a record that was
 * never published. A home with an inspection row keeps every one of
 * those links. "Compare homes in [city]" stays on both pages.
 *
 * Run: npx tsx scripts/test_zero_inspection_links.ts
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { AppRouterContext } from "next/dist/shared/lib/app-router-context.shared-runtime";
import { FacilityOfferBar } from "../src/components/facility/FacilityOfferBar.tsx";
import { FacilityOfferProvider } from "../src/components/facility/offer/FacilityOfferProvider.tsx";
import {
  FacilityNextSteps,
  FacilityRecordOfferButton,
} from "../src/components/facility/profile/FacilityHero.tsx";
import { FacilitySubNav } from "../src/components/facility/profile/FacilitySubNav.tsx";
import type { FacilityProfile } from "../src/lib/facility/loadFacilityProfile.ts";
import { assignOffer } from "../src/lib/facility/offers.ts";

const router = {
  back() {},
  forward() {},
  refresh() {},
  push() {},
  replace() {},
  prefetch() {},
};

function profile(inspectionRows: number): FacilityProfile {
  return {
    facility: {
      name: "Example Home",
      city: "Chandler",
      city_slug: "chandler",
      slug: "example-home",
      state_code: "AZ",
    },
    state: { name: "Arizona", slug: "arizona", code: "AZ" },
    region: null,
    county: { name: "Maricopa", slug: "maricopa" },
    reviews: [],
    rulesCards: [],
    tourQuestions: ["one", "two", "three"],
    faqPairs: [],
    totals: { inspectionRows },
  } as FacilityProfile;
}

function page(inspectionRows: number): string {
  const tree = createElement(
    AppRouterContext.Provider,
    { value: router as never },
    createElement(
      FacilityOfferProvider,
      {
        offer: assignOffer("home", "AZ"),
        facilityId: "home",
        facilityName: "Example Home",
        stateCode: "AZ",
      },
      createElement(
        "div",
        null,
        createElement(FacilitySubNav, { profile: profile(inspectionRows) }),
        createElement(FacilityNextSteps, {
          inspectionRows,
          linksToReports: true,
          inspectionsHref: "/arizona/chandler/example-home/inspections",
          cityHref: "/arizona/chandler",
          cityName: "Chandler",
        }),
        createElement(FacilityRecordOfferButton, { inspectionRows }),
        createElement(FacilityOfferBar, { inspectionRows }),
      ),
    ),
  );
  return renderToStaticMarkup(tree);
}

const empty = page(0);
const inspected = page(3);

function absentAndPresent(name: string, pattern: RegExp): void {
  assert.doesNotMatch(empty, pattern, `${name} stays off a zero-inspection page`);
  assert.match(inspected, pattern, `${name} stays on a page with inspections`);
}

absentAndPresent("View inspection record", /View inspection record/);
absentAndPresent("Full citation reports", /Full citation reports/);
absentAndPresent("hero and sticky Get the full record buttons", /(?:Get|Email me) the full record/);
assert.equal(empty.split(/(?:Get|Email me) the full record/).length - 1, 0);
assert.equal(inspected.split(/(?:Get|Email me) the full record/).length - 1, 2);
absentAndPresent("sticky Get the full record bar", /aria-label="Facility offer"/);
absentAndPresent("top-nav Peer comparison", /href="#peer"/);
absentAndPresent("top-nav Record", /href="#record"/);
absentAndPresent("top-nav Full record", /href="#full-record"/);
absentAndPresent("top-nav Full record button", /Full record →|Email me the record →/);

assert.match(empty, /Compare homes in Chandler/);
assert.match(inspected, /Compare homes in Chandler/);

const hero = readFileSync("src/components/facility/profile/FacilityHero.tsx", "utf8");
assert.equal(hero.includes("<FacilityNextSteps"), true);
assert.equal(hero.includes("<FacilityRecordOfferButton"), true);
const facilityPage = readFileSync("src/app/[state]/[city]/[facility]/page.tsx", "utf8");
assert.equal(
  facilityPage.includes("<FacilityOfferBar inspectionRows={profile.totals.inspectionRows} />"),
  true,
);

console.log("test_zero_inspection_links: ok");
