/**
 * Why these checks exist:
 * Listing every licensed home must not water down a memory-care comparison.
 * A labeled home is measured against memory-care homes first and against
 * every licensed home second. A home without that label gets only the
 * overall line, and the page does not call it memory care.
 * The draft route that shows unpublished homes stays off in production.
 *
 * Run: npx tsx scripts/test_mc_cohorts.ts
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { listedInMemoryCareGroup } from "../src/lib/city-hub/careSetting.ts";
import { FacilityBrowseLinks } from "../src/components/facility/FacilityBrowseLinks.tsx";
import { FacilityCost } from "../src/components/facility/profile/FacilityCost.tsx";
import { draftPreviewEnabled } from "../src/lib/facility/draftPreview.ts";
import { basisLineVisible } from "../src/lib/facility/memoryCareBasis.ts";
import { facilityPageNoun } from "../src/lib/facility/pageCopy.ts";
import { listingBucket } from "../src/lib/facility/productionAllowList.ts";
import { MN_ELDER_EXCEPTION_IDS } from "../src/lib/facility/mnElderExceptionIds.ts";
import {
  cohortSizes,
  draftCohortSizes,
  draftChartMedianLabel,
  draftNamedCohortSentence,
  eligibleUnderNewGate,
  inDraftCohort,
  layerPresentation,
  otherLicensedSectionTitle,
  peerComparisonLines,
  type GateHome,
} from "../src/lib/facility/peerCohort.ts";
import { GOVERNANCE_24_WORDS } from "../src/lib/seo/governance.ts";
import { footerCareHomesSentence } from "../src/lib/states.ts";
import { buildFacilityDirectAnswer } from "../src/lib/seo/meta.ts";
import { buildFacilityFaqPairs } from "../src/lib/seo/schema.ts";
import { draftRowIsFresh, loadDraftCohortCounts, unapprovedTier1FlagIds } from "../src/lib/facility/draftCohorts.ts";

const BANNED = /does not offer memory care|clean record|top-rated|\bbest\b/i;

function home(partial: Partial<GateHome> & Pick<GateHome, "id" | "servesMemoryCare">): GateHome {
  return {
    beds: 10,
    licenseStatus: "LICENSED",
    mcReviewStatus: "auto_published",
    fresh: true,
    publishable: false,
    stateCode: "OR",
    inspectionCount: 1,
    ...partial,
  };
}

const labeled = peerComparisonLines({
  stateName: "Oregon",
  servesMemoryCare: true,
  beds: 10,
  peerSet: { n: 4, fallback_level: 1 },
  draft: { overallN: 1364, memoryCareN: 37 },
});
assert.equal(labeled.length, 2);
assert.equal(labeled[0]?.kind, "memory-care");
assert.equal(labeled[0]?.n, 37);
assert.match(labeled[0]?.line ?? "", /compared to 37 Oregon memory-care facilities/);
assert.equal(labeled[1]?.kind, "overall");
assert.equal(labeled[1]?.n, 1364);
assert.match(labeled[1]?.line ?? "", /compared to 1,364 Oregon licensed facilities/);
assert.equal(labeled[0]?.fromSnapshot, false);

const unlabeled = peerComparisonLines({
  stateName: "California",
  servesMemoryCare: false,
  beds: 111,
  peerSet: { n: 8, fallback_level: 0 },
  draft: { overallN: 438, memoryCareN: 302 },
});
assert.equal(unlabeled.length, 1);
assert.equal(unlabeled[0]?.kind, "overall");
assert.equal(unlabeled[0]?.n, 438);
assert.doesNotMatch(unlabeled[0]?.line ?? "", /memory care/i);

const legacy = peerComparisonLines({
  stateName: "Oregon",
  servesMemoryCare: true,
  beds: 20,
  peerSet: { n: 12, fallback_level: 0 },
});
assert.equal(legacy.length, 1);
assert.equal(legacy[0]?.kind, "legacy");
assert.doesNotMatch(legacy[0]?.line ?? "", /memory-care/);

const peers = [
  home({ id: "mc", servesMemoryCare: true, licenseType: "ALF", name: "Memory ALF", passesValue: true }),
  home({ id: "other", servesMemoryCare: false, licenseType: "ALF", name: "Other ALF", passesValue: true }),
  home({ id: "closed", servesMemoryCare: false, licenseStatus: "CLOSED", licenseType: "ALF" }),
  home({ id: "nf", servesMemoryCare: false, licenseType: "NF", name: "Nursing Home", passesValue: true }),
];
const sizes = cohortSizes(peers, "small");
assert.equal(sizes.memoryCare, 1);
assert.equal(sizes.overall, 2);
assert.equal(sizes.nursing, 1);
assert.ok(sizes.overall > sizes.memoryCare);

assert.equal(
  eligibleUnderNewGate({
    licenseStatus: "LICENSED",
    mcReviewStatus: "auto_published",
    fresh: true,
    publishable: false,
    stateCode: "CA",
    servesMemoryCare: false,
  }),
  false,
);
assert.equal(
  eligibleUnderNewGate({
    licenseStatus: "LICENSED",
    mcReviewStatus: "auto_published",
    fresh: true,
    publishable: false,
    stateCode: "CA",
    servesMemoryCare: false,
    licenseType: "RCFE",
    name: "Pasadena Villa",
    passesValue: true,
  }),
  true,
);
assert.equal(
  eligibleUnderNewGate({
    licenseStatus: "LICENSED",
    mcReviewStatus: "reviewed_reject",
    fresh: true,
    publishable: false,
    stateCode: "CA",
  }),
  false,
);
assert.equal(
  eligibleUnderNewGate({
    licenseStatus: "CLOSED",
    mcReviewStatus: "auto_published",
    fresh: true,
    publishable: false,
    stateCode: "CA",
  }),
  false,
);
assert.equal(
  eligibleUnderNewGate({
    licenseStatus: "LICENSED",
    mcReviewStatus: "auto_published",
    fresh: false,
    publishable: false,
    stateCode: "OR",
  }),
  false,
);
assert.equal(
  eligibleUnderNewGate(
    {
      licenseStatus: "LICENSED",
      mcReviewStatus: "auto_published",
      fresh: true,
      publishable: false,
      stateCode: "CA",
      licenseType: "GENERAL ACUTE CARE HOSPITAL",
      servesMemoryCare: false,
      passesValue: true,
    },
    {},
  ),
  true,
);
assert.equal(
  eligibleUnderNewGate(
    {
      licenseStatus: "LICENSED",
      mcReviewStatus: "auto_published",
      fresh: true,
      publishable: false,
      stateCode: "CA",
      licenseType: "GENERAL ACUTE CARE HOSPITAL",
    },
    { CA: ["RESIDENTIAL CARE ELDERLY"] },
  ),
  false,
);

const answer = buildFacilityDirectAnswer({
  name: "Hayworth Terrace",
  city: "Los Angeles",
  stateName: "California",
  stateCode: "CA",
  regulatorAbbr: "CDSS",
  licenseNumber: "320420",
  inspectionCount: 4,
  citationCount: 12,
  lastInspected: "March 2, 2024",
  beds: 111,
  basisRecorded: false,
});
assert.ok(answer);
assert.doesNotMatch(answer ?? "", /memory care/i);
assert.doesNotMatch(answer ?? "", /not yet recorded/i);
assert.equal(
  facilityPageNoun({ stateCode: "CA", basisRecorded: false }).includes("memory care"),
  false,
);

const faq = buildFacilityFaqPairs({
  facilityName: "Hayworth Terrace",
  stateName: "California",
  stateCode: "CA",
  pageUrl: "https://www.starlynncare.com/california/los-angeles/hayworth-terrace-320420",
  inspectionCount: 4,
  deficiencyCount: 12,
  countsCoverThreeYears: true,
  lastInspectionDate: "2024-03-02",
  lastInspectionType: "annual",
  lastInspectionIsComplaint: false,
  seriousFindings: [],
  percentile: null,
  memoryCareLabel: "Memory-care basis not yet recorded from the state file.",
  memoryCareRecorded: false,
  licenseNumber: "320420",
  licenseUrl: null,
  regulatorName: "California Department of Social Services",
  regulatorAbbr: "CDSS",
});
assert.equal(faq.some((pair) => /memory care/i.test(pair.q) || /memory care/i.test(pair.a)), false);

assert.equal(
  basisLineVisible({
    recorded: false,
    kind: "none",
    label: "Memory-care basis not yet recorded from the state file.",
    regulator: "CDSS",
    regulatorShort: "CDSS",
    sourceUrl: null,
    quote: null,
    checkedOn: null,
  }),
  false,
);

const cityHomes = [
  { name: "Memory home", servesMemoryCare: true },
  { name: "Other home", servesMemoryCare: false },
];
const memoryCareSection = cityHomes.filter((row) =>
  listedInMemoryCareGroup({
    stateSlug: "california",
    servesMemoryCare: row.servesMemoryCare,
    memoryCareDisclosureFiled: false,
  }),
);
const otherSection = cityHomes.filter((row) => !memoryCareSection.includes(row));
assert.deepEqual(memoryCareSection.map((row) => row.name), ["Memory home"]);
assert.equal(otherSection.some((row) => row.servesMemoryCare), false);
const otherTitle = otherLicensedSectionTitle("Oakland");
assert.equal(otherTitle, "Other licensed assisted living and residential care homes in Oakland");
assert.doesNotMatch(otherTitle, /memory care/i);
assert.doesNotMatch(otherTitle, BANNED);

assert.equal(draftPreviewEnabled({ VERCEL_ENV: "production" }), false);
assert.equal(draftPreviewEnabled({}), false);
assert.equal(draftPreviewEnabled({ VERCEL_ENV: undefined }), false);
assert.equal(draftPreviewEnabled({ VERCEL_ENV: "preview" }), true);

const unpublished = home({ id: "new", servesMemoryCare: false, publishable: false, passesValue: true });
assert.equal(
  inDraftCohort({ ...unpublished, stateCode: "OR", licenseType: "ALF", name: "Redwood Terrace" }),
  true,
);
assert.equal(
  inDraftCohort({ ...unpublished, passesValue: false, stateCode: "OR", licenseType: "ALF", name: "Redwood Terrace" }),
  false,
);
assert.equal(
  inDraftCohort({ ...unpublished, stateCode: "OR", licenseType: "NF", facilityType: "Nursing Home", name: "Amber Lane" }),
  true,
);
assert.equal(
  inDraftCohort({
    ...unpublished,
    stateCode: "OR",
    licenseType: "RCF",
    orFacilityType: "",
    name: "Autumn Garden Memory Rcf",
    servesMemoryCare: true,
  }),
  false,
);
assert.equal(
  inDraftCohort({ ...home({ id: "pub", servesMemoryCare: true, publishable: true }), stateCode: "OR", licenseType: "NF" }),
  true,
);
assert.equal(
  inDraftCohort({ ...unpublished, stateCode: "CA", licenseType: "RESIDENTIAL CARE ELDERLY", name: "A Grand Home Care" }),
  true,
);
assert.equal(
  inDraftCohort({ ...unpublished, stateCode: "OR", licenseType: "ALF", name: "A Grand Home Care" }),
  false,
);
assert.equal(
  inDraftCohort({ ...unpublished, stateCode: "OR", licenseType: "ALF", name: "Fountain of Youth" }),
  true,
);
assert.equal(
  inDraftCohort({ ...unpublished, stateCode: "OR", licenseType: "ALF", name: "Youth House" }),
  false,
);
assert.equal(
  inDraftCohort({ ...unpublished, stateCode: "CO", licenseType: "ALR/BISL", name: "Plain Home" }),
  false,
);
assert.equal(inDraftCohort({ ...unpublished, stateCode: "TX", licenseType: "TYPE B", name: "Texas Home" }), true);
assert.equal(
  inDraftCohort({ ...unpublished, stateCode: "TX", publishable: true, licenseType: "TYPE B", name: "Texas Published" }),
  true,
);
assert.equal(
  eligibleUnderNewGate({ ...unpublished, stateCode: "TX", licenseType: "TYPE B", name: "Texas Home", passesValue: false }),
  false,
);
assert.equal(
  eligibleUnderNewGate({ ...unpublished, stateCode: "TX", licenseType: "TYPE B", name: "Texas Home", passesValue: true }),
  true,
);

const standInHomes: GateHome[] = [
  home({ id: "alf", servesMemoryCare: false, stateCode: "OR", licenseType: "ALF", name: "Elder ALF", passesValue: true }),
  home({ id: "nf", servesMemoryCare: false, stateCode: "OR", licenseType: "NF", name: "Nursing", passesValue: true }),
  home({ id: "kept", servesMemoryCare: true, publishable: true, stateCode: "OR", licenseType: "NF", name: "Already listed" }),
];
assert.deepEqual(draftCohortSizes(standInHomes, "small"), { overall: 1, memoryCare: 0, nursing: 2 });
const nursingOnly = standInHomes.filter((row) => listingBucket(row) === "nursing");
assert.equal(nursingOnly.length, 2);
assert.equal(nursingOnly.every((row) => row.licenseType === "NF"), true);
const elderOnly = standInHomes.filter((row) => listingBucket(row) === "elder");
assert.equal(elderOnly.some((row) => listingBucket(row) === "nursing"), false);
assert.equal(
  facilityPageNoun({ stateCode: "OR", basisRecorded: true, nursingHome: true }),
  "licensed nursing home",
);
assert.doesNotMatch(
  facilityPageNoun({ stateCode: "OR", basisRecorded: true, nursingHome: true }),
  /memory care/i,
);
const nursingSentence = draftNamedCohortSentence({
  stateName: "Oregon",
  servesMemoryCare: true,
  figures: {
    overallN: 0,
    memoryCareN: 0,
    severityValue: 0.5,
    overallMedian: null,
    memoryCareMedian: null,
    nursing: true,
    nursingN: 40,
    nursingMedian: 0.2,
  },
});
assert.match(nursingSentence ?? "", /40 Oregon nursing facilities/);
assert.doesNotMatch(nursingSentence ?? "", /memory care/i);
const movedId = [...MN_ELDER_EXCEPTION_IDS][0];
assert.equal(
  listingBucket({ id: movedId, stateCode: "MN", name: "Adeg Group Home Llc", licenseType: "AL" }),
  "elder",
);
assert.equal(listingBucket({ stateCode: "OR", licenseType: "AFH", orFacilityType: "" }), "out");
assert.equal(listingBucket({ stateCode: "OR", licenseType: "AFH", orFacilityType: "AFH" }), "elder");
assert.equal(listingBucket({ stateCode: "MN", name: "St Elizabeth Hospital", licenseType: "AL" }), "out");
assert.equal(listingBucket({ stateCode: "AZ", name: "Heritage Lane Behavioral East", licenseType: "ALH" }), "out");

const figures = {
  overallN: 194,
  memoryCareN: 40,
  severityValue: 1.25,
  overallMedian: 0.4,
  memoryCareMedian: 0.9,
};
const labeledSentence = draftNamedCohortSentence({ stateName: "Oregon", servesMemoryCare: true, figures });
assert.match(labeledSentence ?? "", /against a median of 0\.90 among 40 Oregon memory-care homes of similar size/);
const unlabeledSentence = draftNamedCohortSentence({ stateName: "California", servesMemoryCare: false, figures });
assert.match(unlabeledSentence ?? "", /against a median of 0\.40 among 194 California licensed homes of similar size/);
assert.doesNotMatch(unlabeledSentence ?? "", /memory-care/);
assert.equal(
  layerPresentation({
    kind: "overall",
    n: 194,
    line: "compared to 194 California licensed facilities",
    fromSnapshot: false,
    severityValue: 1.2,
    severityMedian: 0.4,
  })?.figure,
  "Weighted citations per bed 1.20. The cohort median is 0.40.",
);
assert.equal(
  layerPresentation({
    kind: "overall",
    n: 7,
    line: "compared to 7 Colorado licensed facilities",
    fromSnapshot: false,
    severityValue: 1,
    severityMedian: 0.2,
  })?.figure,
  null,
);
assert.equal(
  layerPresentation({
    kind: "overall",
    n: 194,
    line: "compared to 194 California licensed facilities",
    fromSnapshot: false,
  }),
  null,
);

const nonBasisPage = [
  facilityPageNoun({ stateCode: "CA", basisRecorded: false }),
  facilityPageNoun({ stateCode: "OR", basisRecorded: false }),
  GOVERNANCE_24_WORDS,
  unlabeledSentence ?? "",
  renderToStaticMarkup(
    createElement(FacilityCost, {
      rows: [],
      stateCode: "CA",
      stateName: "California",
      memoryCare: false,
    }),
  ),
  renderToStaticMarkup(
    createElement(FacilityCost, {
      rows: [],
      stateCode: "OR",
      stateName: "Oregon",
      memoryCare: false,
    }),
  ),
  renderToStaticMarkup(
    createElement(FacilityBrowseLinks, {
      cityDisplayName: "Pasadena",
      citySlug: "pasadena",
      stateSlug: "california",
      stateDisplayName: "California",
    }),
  ),
].join("\n");
assert.doesNotMatch(nonBasisPage, /memory care/i);
const cityHeading = "Memory care in Oakland";
assert.match(cityHeading, /memory care/i);

assert.equal(
  draftChartMedianLabel({
    unit: "weighted-citations-per-bed",
    stateName: "California",
    servesMemoryCare: false,
    n: figures.overallN,
    median: figures.overallMedian,
  }),
  null,
);
assert.equal(
  draftChartMedianLabel({
    unit: "citations-per-month",
    stateName: "California",
    servesMemoryCare: false,
    n: 194,
    median: 1,
  }),
  "Median among 194 California licensed facilities · dashed",
);
const footerSentence = footerCareHomesSentence(["Missouri", "Colorado"]);
assert.equal(
  footerSentence,
  "We index licensed care homes in Missouri, Colorado against each state's own public inspection record.",
);
assert.doesNotMatch(footerSentence, /Coloradoagainst/);

// Draft city pages use the same Washington adult-family-home records check
// as production. A missing check, or an unapproved Tier 1 flag, is not fresh.
// A recent inspection does not replace that check. A live home stays listed.
const waAfh = {
  state_code: "WA",
  wa_facility_type: "AFH",
  state_records_checked_at: "2026-10-01",
};
assert.equal(draftRowIsFresh(waAfh, false, false, 48), true);
assert.equal(draftRowIsFresh({ ...waAfh, state_records_checked_at: null }, true, false, 48), false);
assert.equal(draftRowIsFresh(waAfh, true, true, 48), false);
assert.equal(draftRowIsFresh({ ...waAfh, wa_facility_type: "ALF" }, false, false, 48), false);
assert.equal(draftRowIsFresh({ ...waAfh, wa_facility_type: "ALF" }, true, true, 48), true);
assert.equal(
  draftRowIsFresh(
    { state_code: "CA", wa_facility_type: null, state_records_checked_at: null },
    false,
    false,
    null,
  ),
  true,
);
const unpublishedAfh = home({
  id: "wa-afh-unpublished",
  servesMemoryCare: true,
  stateCode: "WA",
  waFacilityType: "AFH",
  licenseType: null,
  publishable: false,
  passesValue: true,
  fresh: draftRowIsFresh(waAfh, false, false, 48),
});
assert.equal(eligibleUnderNewGate(unpublishedAfh), true);
assert.equal(
  eligibleUnderNewGate({
    ...unpublishedAfh,
    fresh: draftRowIsFresh({ ...waAfh, state_records_checked_at: null }, false, false, 48),
  }),
  false,
);
assert.equal(
  inDraftCohort(
    home({
      id: "wa-afh-live",
      servesMemoryCare: true,
      stateCode: "WA",
      waFacilityType: "AFH",
      publishable: true,
      fresh: false,
    }),
  ),
  true,
);
const cityLoader = readFileSync("src/lib/facility/draftCohorts.ts", "utf8");
const cityFn = cityLoader.slice(cityLoader.indexOf("export async function loadDraftCityHomes"));
assert.equal(cityFn.includes("draftRowIsFresh"), true);
assert.equal(cityFn.includes("unapprovedTier1Ids"), true);
const flagsFn = cityLoader.slice(
  cityLoader.indexOf("async function unapprovedTier1Ids"),
  cityLoader.indexOf("async function idsWithAnyInspection"),
);
assert.equal(flagsFn.includes("getServiceClient()"), true);
assert.equal(flagsFn.includes("tryPublicSupabaseClient"), false);

async function unapprovedFlagIsNotFresh(): Promise<void> {
  const waAfh = {
    state_code: "WA",
    wa_facility_type: "AFH",
    state_records_checked_at: "2026-11-01",
  };
  const blocked = await unapprovedTier1FlagIds(async () => ({
    data: [{ facility_id: "wa-flagged" }],
    error: null,
  }));
  const flaggedFresh = draftRowIsFresh(waAfh, false, blocked.has("wa-flagged"), 48);
  assert.equal(flaggedFresh, false);
  assert.equal(
    eligibleUnderNewGate(
      home({
        id: "wa-flagged",
        servesMemoryCare: true,
        stateCode: "WA",
        waFacilityType: "AFH",
        licenseType: null,
        publishable: false,
        fresh: flaggedFresh,
      }),
    ),
    false,
  );

  const clear = await unapprovedTier1FlagIds(async () => ({ data: [], error: null }));
  const clearFresh = draftRowIsFresh(waAfh, false, clear.has("wa-clear"), 48);
  assert.equal(clearFresh, true);
  assert.equal(
    eligibleUnderNewGate(
      home({
        id: "wa-clear",
        servesMemoryCare: true,
        stateCode: "WA",
        waFacilityType: "AFH",
        licenseType: null,
        publishable: false,
        passesValue: true,
        fresh: clearFresh,
      }),
    ),
    true,
  );

  await assert.rejects(
    () =>
      unapprovedTier1FlagIds(async () => ({
        data: null,
        error: { message: "permission denied for table facility_compliance_flags" },
      })),
    /permission denied for table facility_compliance_flags/,
  );
}

async function draftStaysOff(): Promise<void> {
  const saved = process.env.VERCEL_ENV;
  delete process.env.VERCEL_ENV;
  assert.equal(await loadDraftCohortCounts({ stateCode: "CA", beds: 10, servesMemoryCare: false }), null);
  process.env.VERCEL_ENV = "production";
  assert.equal(await loadDraftCohortCounts({ stateCode: "OR", beds: 40, servesMemoryCare: true }), null);
  if (saved === undefined) delete process.env.VERCEL_ENV;
  else process.env.VERCEL_ENV = saved;
}

void unapprovedFlagIsNotFresh().then(() => draftStaysOff()).then(() => {

const draftRoute = readFileSync("src/app/draft/[state]/[city]/[facility]/page.tsx", "utf8");
assert.match(draftRoute, /draftPreviewEnabled/);
assert.match(draftRoute, /index: false, follow: false/);
assert.doesNotMatch(draftRoute, BANNED);

const cohortSrc = readFileSync("src/lib/facility/peerCohort.ts", "utf8");
assert.doesNotMatch(cohortSrc, BANNED);
assert.doesNotMatch(cohortSrc, /0 citations/);

  console.log("test_mc_cohorts: ok");
}).catch((err: unknown) => {
  console.error(err);
  process.exit(1);
});
