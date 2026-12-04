/**
 * Why this exists:
 * The hero's last-visit line printed " · no findings" whenever the newest
 * visit had zero deficiencies. Texas has not published that window, so a
 * zero there is not a clean visit. Other states still get the same label.
 *
 * Run: npm run test:hero-visit-suffix
 */
import assert from "node:assert/strict";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { AppRouterContext } from "next/dist/shared/lib/app-router-context.shared-runtime";
import { FacilityHero } from "../src/components/facility/profile/FacilityHero.tsx";
import { FacilityOfferProvider } from "../src/components/facility/offer/FacilityOfferProvider.tsx";
import type { FacilityProfile, InspectionRow } from "../src/lib/facility/loadFacilityProfile.ts";
import { assignOffer } from "../src/lib/facility/offers.ts";
import { getStateProfileConfig } from "../src/lib/states/profileConfig.ts";
import type { StateInfo } from "../src/lib/states.ts";

const router = {
  back() {},
  forward() {},
  refresh() {},
  push() {},
  replace() {},
  prefetch() {},
};

const VISIT_DATE = "2024-06-01";

function inspection(stateCode: string): InspectionRow {
  return {
    id: `${stateCode}-visit`,
    inspection_date: VISIT_DATE,
    inspection_type: "Annual",
    is_complaint: false,
    complaint_id: null,
    total_deficiency_count: 0,
    narrative_summary: null,
    source_url: null,
    source_event_id: null,
    source_agency: null,
    raw_data: {},
  };
}

function profile(state: StateInfo): FacilityProfile {
  const row = inspection(state.code);
  return {
    degraded: false,
    degradedReasons: [],
    facility: {
      id: `${state.code}-home`,
      name: `${state.name} Example Home`,
      city: "Example City",
      city_slug: "example-city",
      slug: "example-home",
      state_code: state.code,
      care_category: "alf_general",
      beds: 20,
    },
    state,
    region: null,
    county: null,
    cfg: getStateProfileConfig(state.code),
    inspections: [row],
    recordInspections: [row],
    deficienciesByInspection: new Map(),
    totals: {
      inspections: 1,
      deficiencies: 0,
      allTimeDeficiencies: 0,
      typeA: 0,
      typeB: 0,
      other: 0,
      substantiatedWithoutRows: 0,
      lastCitation: null,
      lastCitationAllTime: null,
      olderCitation: false,
      earliestInspectionDate: "2020-01-15",
      inspectionRows: 1,
      citationsByInspection: [],
      citationsByYear: {},
    },
    windowComplaints: 0,
    combinedVisitNote: null,
    snapshot: null,
    draftCohorts: null,
    photoUrls: [],
    photoSources: [],
    latestInspection: {
      date: VISIT_DATE,
      type: "Annual",
      isComplaint: false,
      precision: "day",
      kindLabel: "Annual",
    },
    latestComplaint: null,
    memoryCareBasis: {
      recorded: false,
      kind: "none",
      label: "",
      regulator: state.code === "TX" ? "HHSC" : "CDSS",
      regulatorShort: state.code === "TX" ? "HHSC" : "CDSS",
      sourceUrl: null,
      quote: null,
      checkedOn: null,
    },
    waMcSignals: null,
    orMcSignals: null,
    addressSuccessor: null,
    reviews: [],
  } as FacilityProfile;
}

function renderHero(state: StateInfo): string {
  const home = profile(state);
  const tree = createElement(
    AppRouterContext.Provider,
    { value: router as never },
    createElement(
      FacilityOfferProvider,
      {
        offer: assignOffer(home.facility.id, state.code),
        facilityId: home.facility.id,
        facilityName: home.facility.name,
        stateCode: state.code,
      },
      createElement(FacilityHero, { profile: home }),
    ),
  );
  return renderToStaticMarkup(tree);
}

const texas = renderHero({ slug: "texas", code: "TX", name: "Texas" });
const california = renderHero({ slug: "california", code: "CA", name: "California" });

for (const banned of ["no findings", "0 citations", "clean", "no citations"]) {
  assert.equal(
    texas.toLowerCase().includes(banned),
    false,
    `Texas hero rendered ${banned}`,
  );
}
assert.match(texas, /HHSC has not published a citation count/);
assert.match(california, /· no findings/);
assert.doesNotMatch(california, /HHSC has not published a citation count/);

console.log("test_hero_visit_suffix: ok");
