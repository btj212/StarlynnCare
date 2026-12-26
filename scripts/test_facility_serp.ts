import assert from "node:assert/strict";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { HomeSampleFacilityCard } from "../src/components/home/HomeSampleFacilityCard.tsx";
import { comparisonFieldsFromSnapshot } from "../src/components/home/homeSampleFacilityTypes.ts";
import { FacilityPeerRank } from "../src/components/facility/profile/FacilityPeerRank.tsx";
import { FacilityRecord } from "../src/components/facility/profile/FacilityRecord.tsx";
import { TrustBadge } from "../src/components/shortlist/CompareCard.tsx";
import type { FacilityProfile } from "../src/lib/facility/loadFacilityProfile.ts";
import {
  listAbsenceLabel,
  scopeGridAbsenceLabel,
  stateWithholdsWindowCitations,
  timelineAbsenceLabel,
  visitAbsenceLabel,
} from "../src/lib/facility/pageCopy.ts";
import { snapshotForProfile } from "../src/lib/facility/snapshotPublic.ts";
import { assembleTitleCitations, titleCitationRowsFromLoaded } from "../src/lib/facility/titleCitations.ts";
import type { ShortlistItem } from "../src/lib/shortlist/context.tsx";
import {
  buildFacilityDescription,
  buildFacilityDirectAnswer,
  buildFacilityRecordSentence,
  buildFacilityReportsTitle,
  buildFacilitySnippet,
  buildFacilityTitle,
  buildStateHubTitle,
} from "../src/lib/seo/meta.ts";
import { buildFacilityFaqPairs, buildLocalBusinessForFacility } from "../src/lib/seo/schema.ts";
import type { Facility } from "../src/lib/types.ts";
import { displayCityName, displayStreetAddress } from "../src/lib/resolveListingRegion.ts";
import { facilityDisplayName } from "../src/lib/facility/aliases.ts";
import { pickNearbyFacilities, type NearbyHome } from "../src/lib/facility/nearbyFacilities.ts";

const longName = "The Heritage at Brookdale Tanque Verde Estates";

const titled = buildFacilityTitle({
  name: "Brookdale Tanque Verde",
  stateName: "Arizona",
  city: "Tucson",
  citationCount: 5,
  inspectionCount: 4,
  reviewCount: 0,
  lastInspectionDate: "2024-09-12",
  // All 5 citations are on the Sep 2024 visit. The other visits had none.
  citationsByInspection: [{ date: "2024-09-12", count: 5 }],
  citationsByYear: { 2024: 5 },
});
assert.equal(titled, "Brookdale Tanque Verde, Tucson — 5 citations, inspected Sep 2024");
assert.equal(titled.includes("Top"), false);
assert.equal(titled.includes("Memory Care"), false);
assert.ok(titled.length <= 70);
assert.equal(titled.includes("Inspection Record & Citations"), false);

const withReviews = buildFacilityTitle({
  name: "Short Home",
  stateName: "Arizona",
  city: "Mesa",
  citationCount: 1,
  inspectionCount: 2,
  reviewCount: 3,
  lastInspectionDate: "2025-03-01",
  citationsByInspection: [{ date: "2025-03-01", count: 1 }],
  citationsByYear: { 2025: 1 },
});
assert.equal(withReviews, "Short Home, Mesa — 1 citation, inspected Mar 2025");
assert.equal(withReviews.includes("Top"), false);
assert.equal(withReviews.includes("Memory Care"), false);
assert.ok(withReviews.length <= 70);

const noRecord = buildFacilityTitle({
  name: "Quiet Cottage",
  stateName: "Oregon",
  city: "Portland",
  citationCount: 0,
  inspectionCount: 0,
  reviewCount: 0,
});
assert.equal(noRecord, "Quiet Cottage, Portland — Licensed Care Facility");
assert.equal(/memory care/i.test(noRecord), false);

const licenseFallbacks: Array<{
  name: string;
  city: string;
  stateName: string;
  licenseLabel: string;
  expect: string;
}> = [
  {
    name: "Quiet Cottage",
    city: "Portland",
    stateName: "Oregon",
    licenseLabel: "RCF",
    expect: "Quiet Cottage, Portland — Licensed Residential Care Facility",
  },
  {
    name: "Quiet Cottage",
    city: "Eugene",
    stateName: "Oregon",
    licenseLabel: "ALF",
    expect: "Quiet Cottage, Eugene — Licensed Assisted Living",
  },
  {
    name: "Plain Home",
    city: "Denver",
    stateName: "Colorado",
    licenseLabel: "Assisted living",
    expect: "Plain Home, Denver — Licensed Assisted Living",
  },
  {
    name: "Bo",
    city: "Kent",
    stateName: "California",
    licenseLabel: "RCFE",
    expect: "Bo, Kent — Licensed Residential Care Facility for the Elderly",
  },
  {
    name: "Plain Home",
    city: "Sacramento",
    stateName: "California",
    licenseLabel: "RCFE",
    expect: "Plain Home, Sacramento — Licensed RCFE",
  },
  {
    name: "Plain Home",
    city: "Philadelphia",
    stateName: "Pennsylvania",
    licenseLabel: "Personal care",
    expect: "Plain Home, Philadelphia — Licensed Personal Care",
  },
  {
    name: "Sunrise Memory Care",
    city: "Bend",
    stateName: "Oregon",
    licenseLabel: "Memory Care",
    expect: "Sunrise Memory Care, Bend — Licensed Care Facility",
  },
];
for (const row of licenseFallbacks) {
  const title = buildFacilityTitle({
    name: row.name,
    stateName: row.stateName,
    city: row.city,
    citationCount: 0,
    inspectionCount: 0,
    reviewCount: 0,
    licenseLabel: row.licenseLabel,
  });
  assert.equal(title, row.expect);
  assert.ok(title.length <= 70, title);
  assert.equal(/memory care/i.test(title), /memory care/i.test(row.name), title);
}
const azDirectedNoInspection = buildFacilityTitle({
  name: "Desert Home",
  stateName: "Arizona",
  stateCode: "AZ",
  city: "Mesa",
  citationCount: 0,
  inspectionCount: 0,
  reviewCount: 0,
  azLicenseLevel: "Directed Care",
  licenseLabel: "Assisted Living Home",
});
assert.equal(azDirectedNoInspection, "Desert Home, Mesa: Directed Care Home");
assert.doesNotMatch(azDirectedNoInspection, /Memory Care/);

const azPersonalNoInspection = buildFacilityTitle({
  name: "Desert Home",
  stateName: "Arizona",
  stateCode: "AZ",
  city: "Mesa",
  citationCount: 0,
  inspectionCount: 0,
  reviewCount: 0,
  azLicenseLevel: "Personal Care",
  licenseLabel: "Personal Care Home",
});
assert.equal(azPersonalNoInspection, "Desert Home, Mesa — Licensed Personal Care Home");
assert.doesNotMatch(azPersonalNoInspection, /Directed Care/);
assert.doesNotMatch(azPersonalNoInspection, /Memory Care/);

const azPersonalWithCitations = buildFacilityTitle({
  name: "Desert Home",
  stateName: "Arizona",
  stateCode: "AZ",
  city: "Mesa",
  citationCount: 2,
  inspectionCount: 1,
  reviewCount: 0,
  lastInspectionDate: "2026-03-01",
  citationsByInspection: [{ date: "2026-03-01", count: 2 }],
  citationsByYear: { 2026: 2 },
  azLicenseLevel: "Personal Care",
  licenseLabel: "Personal Care Home",
});
assert.equal(azPersonalWithCitations, "Desert Home, Mesa — 2 citations, inspected Mar 2026");
assert.doesNotMatch(azPersonalWithCitations, /Directed Care/);

const namedMc = licenseFallbacks.find((row) => row.name === "Sunrise Memory Care");
assert.ok(namedMc);
assert.equal(/memory care/i.test(namedMc.name), true);

const clipped = buildFacilityTitle({
  name: longName,
  stateName: "Arizona",
  city: "Tucson",
  citationCount: 12,
  inspectionCount: 8,
  reviewCount: 4,
  lastInspectionDate: "2024-01-01",
  citationsByInspection: [{ date: "2024-01-01", count: 12 }],
  citationsByYear: { 2024: 12 },
});
assert.equal(clipped.startsWith("The Heritage at Brookdale"), true);
assert.ok(clipped.length <= 70);
assert.equal(clipped.includes("Top"), false);
assert.equal(clipped.includes("Memory Care"), false);

const sentence = buildFacilityRecordSentence({
  citationCount: 5,
  inspectionCount: 4,
  lastInspected: "Sep 2024",
  regulatorAbbr: "ADHS",
  licenseNumber: "AL11370C",
});
assert.equal(
  sentence,
  "5 citations in the last 3 years, last inspected Sep 2024, license AL11370C.",
);

const none = buildFacilityRecordSentence({
  citationCount: 0,
  inspectionCount: 0,
  lastInspected: null,
  regulatorAbbr: "ADHS",
  licenseNumber: null,
});
assert.equal(none, null);

const desc = buildFacilityDescription({
  name: "Quiet Cottage",
  stateName: "Oregon",
  city: "Portland",
  citationCount: 0,
  inspectionCount: 0,
  reviewCount: 0,
  agency: "OR DHS",
  lastInspected: null,
});
assert.equal(/review/i.test(desc), false);
assert.match(desc, /No OR DHS inspection is in the records we hold/);
assert.doesNotMatch(desc, /\bon record\b/);
assert.doesNotMatch(desc, /\bTop \d/);

const answer = buildFacilityDirectAnswer({
  name: "Brookdale Tanque Verde",
  city: "Tucson",
  stateName: "Arizona",
  regulatorAbbr: "ADHS",
  licenseNumber: "AL11370C",
  inspectionCount: 4,
  citationCount: 5,
  lastInspected: "Sep 2024",
  beds: 64,
});
assert.ok(answer);
const words = answer.trim().split(/\s+/).length;
assert.ok(words >= 40 && words <= 70, `direct answer was ${words} words: ${answer}`);
assert.match(answer, /Brookdale Tanque Verde/);
assert.match(answer, /Tucson/);
assert.match(answer, /licensed home/);
assert.doesNotMatch(answer, /Directed Care/);
assert.doesNotMatch(answer, /licensed memory care home/);

assert.equal(
  buildStateHubTitle("Pennsylvania", "PA DHS"),
  // The default hub lists every licensed home, not only memory care (2026-12-15).
  "Pennsylvania Licensing Inspection Reports | PA DHS Lookup",
);
assert.equal(
  buildStateHubTitle("Pennsylvania", "PA DHS", "PA"),
  "Pennsylvania Personal Care Home License Search | PA DHS",
);

const reportsTitle = buildFacilityReportsTitle({
  name: "Brookdale Tanque Verde",
  stateName: "Arizona",
  city: "Tucson",
  full: true,
});
assert.equal(
  buildFacilityReportsTitle({ name: "Merrill Gardens", stateName: "Washington", city: "Tacoma", full: false }),
  "Merrill Gardens, Tacoma: WA inspection reports",
);
assert.equal(reportsTitle, "Brookdale Tanque Verde, Tucson: Full AZ inspection reports");
assert.notEqual(reportsTitle, titled);
assert.match(reportsTitle, /inspection reports/i);
assert.doesNotMatch(reportsTitle, /inspected Sep 2024/);

const faq = buildFacilityFaqPairs({
  facilityName: "Brookdale Tanque Verde",
  stateName: "Arizona",
  stateCode: "AZ",
  pageUrl: "https://www.starlynncare.com/arizona/tucson/brookdale-tanque-verde",
  inspectionCount: 4,
  deficiencyCount: 5,
  countsCoverThreeYears: true,
  lastInspectionDate: "2024-09-12",
  lastInspectionType: "annual",
  lastInspectionIsComplaint: false,
  seriousFindings: [],
  percentile: null,
  memoryCareLabel: "ADHS lists a directed care service.",
  licenseNumber: "AL11370C",
  licenseUrl: null,
  regulatorName: "Arizona Department of Health Services",
  regulatorAbbr: "ADHS",
});
const cited = faq.find((pair) => pair.q === "Has Brookdale Tanque Verde been cited by ADHS?");
const counted = faq.find((pair) => pair.q.startsWith("How many"));
assert.ok(cited);
assert.match(cited.a, /5 citations in the last 3 years/);
assert.doesNotMatch(cited.a, /^No\./);
assert.match(counted?.a ?? "", /5 deficiencies/);
assert.equal(cited.a.includes("all time"), false);

const monthOnlySnippet = buildFacilitySnippet({
  facilityName: "Ciel Senior Living",
  stateName: "Washington",
  stateCode: "WA",
  percentile: null,
  citationCount: 2,
  lastInspectionDate: "2024-09-01",
  lastInspected: "June 2026",
  variant: "prose",
  regulatorAbbr: "DSHS",
});
assert.match(monthOnlySnippet, /last inspected June 2026/);
assert.doesNotMatch(monthOnlySnippet, /Sep 2024/);

assert.equal(displayCityName("PORTLAND", "portland"), "Portland");
assert.equal(displayCityName("Tucson", "tucson"), "Tucson");
assert.equal(displayCityName("ST. LOUIS", "st-louis"), "St. Louis");
assert.equal(displayStreetAddress("123 MAIN ST"), "123 Main St");
assert.equal(displayStreetAddress("412 N El Camino Real"), "412 N El Camino Real");

assert.equal(
  faq.some((pair) => /Medicaid|Medi-Cal|secured memory-care/i.test(pair.q)),
  false,
);

const medicaidYes = buildFacilityFaqPairs({
  ...faqInput("Cedar Home", "OR"),
  orAcceptsMedicaid: true,
});
assert.match(
  medicaidYes.find((pair) => pair.q === "Does Cedar Home accept Medicaid?")?.a ?? "",
  /Yes\. Oregon DHS lists Cedar Home as accepting Medicaid/,
);
const medicaidNull = buildFacilityFaqPairs({
  ...faqInput("Cedar Home", "OR"),
  orAcceptsMedicaid: null,
});
assert.equal(medicaidNull.some((pair) => /Medicaid/i.test(pair.q)), false);
const mediCal = buildFacilityFaqPairs(faqInput("Cedar Home", "CA"));
assert.equal(mediCal.some((pair) => /Medi-Cal|Medicaid/i.test(pair.q)), false);

const securedYes = buildFacilityFaqPairs({
  ...faqInput("Mercer Hill at Doylestown", "PA"),
  mcDesignationType: "Secure Dementia Care Unit",
});
assert.match(
  securedYes.find((pair) => /secured memory-care unit/.test(pair.q))?.a ?? "",
  /Secure Dementia Care Unit/,
);
const securedNull = buildFacilityFaqPairs({
  ...faqInput("Mercer Hill at Doylestown", "PA"),
  mcDesignationType: null,
});
assert.equal(securedNull.some((pair) => /secured memory-care unit/.test(pair.q)), false);
const credentialOnly = buildFacilityFaqPairs({
  ...faqInput("Amazing Hearts AFH", "WA"),
  waMemoryCareCertified: null,
});
assert.equal(credentialOnly.some((pair) => /secured memory-care unit/.test(pair.q)), false);
const specialtyIsNotSecured = buildFacilityFaqPairs({
  ...faqInput("Amazing Hearts AFH", "WA"),
  waMemoryCareCertified: null,
  mcDesignationType: null,
});
assert.equal(specialtyIsNotSecured.some((pair) => /secured memory-care unit/.test(pair.q)), false);

assert.equal(
  facilityDisplayName({ name: "LEGACY RETIREMENT RESIDENCE", marketing_name: "Legacy House of Mesa" }),
  "Legacy House of Mesa",
);
assert.equal(facilityDisplayName({ name: "QUIET COTTAGE" }), "Quiet Cottage");

const nearby: NearbyHome[] = [
  { id: "self", name: "Self Home", slug: "self", city_slug: "mesa", city: "Mesa", publishable: true, latitude: "33.4", longitude: "-111.8" },
  { id: "far", name: "Far Home", slug: "far", city_slug: "mesa", city: "Mesa", publishable: true, latitude: "33.9", longitude: "-111.2" },
  { id: "near", name: "Near Home", slug: "near", city_slug: "mesa", city: "Mesa", publishable: true, latitude: "33.41", longitude: "-111.81" },
  { id: "hidden", name: "Hidden Home", slug: "hidden", city_slug: "mesa", city: "Mesa", publishable: false, latitude: "33.40", longitude: "-111.80" },
  { id: "alpha", name: "Alpha Home", slug: "alpha", city_slug: "tucson", city: "Tucson", publishable: true, latitude: "32.2", longitude: "-110.9" },
];
const picked = pickNearbyFacilities({
  selfId: "self",
  citySlug: "mesa",
  latitude: "33.4",
  longitude: "-111.8",
  homes: nearby,
});
assert.deepEqual(picked.map((home) => home.id), ["near", "far", "alpha"]);
assert.equal(picked.some((home) => home.id === "self" || home.id === "hidden"), false);
const alphaOnly = pickNearbyFacilities({
  selfId: "self",
  citySlug: "mesa",
  homes: nearby.map((home) => ({ ...home, latitude: null, longitude: null })),
});
assert.deepEqual(alphaOnly.map((home) => home.id), ["far", "near", "alpha"]);

/**
 * A title may name a citation total only when every citation is on the
 * inspection or in the year that title names. A spread, or a zero, does not.
 */
const multiYear = buildFacilityTitle({
  name: "Harbor House",
  stateName: "California",
  stateCode: "CA",
  city: "Napa",
  citationCount: 22,
  inspectionCount: 4,
  lastInspectionDate: "2026-07-01",
  citationsByInspection: [
    { date: "2026-07-01", count: 10 },
    { date: "2025-03-01", count: 12 },
  ],
  citationsByYear: { 2026: 10, 2025: 12 },
});
assert.equal(multiYear, "Harbor House, CA | State inspection records");
assert.doesNotMatch(multiYear, /22 citations/);

const oneInspection = buildFacilityTitle({
  name: "Harbor House",
  stateName: "California",
  stateCode: "CA",
  city: "Napa",
  citationCount: 22,
  inspectionCount: 3,
  lastInspectionDate: "2026-07-01",
  citationsByInspection: [{ date: "2026-07-01", count: 22 }],
  citationsByYear: { 2026: 22 },
});
assert.equal(oneInspection, "Harbor House, Napa — 22 citations, inspected Jul 2026");

const oneYear = buildFacilityTitle({
  name: "Harbor House",
  stateName: "California",
  stateCode: "CA",
  city: "Napa",
  citationCount: 14,
  inspectionCount: 2,
  lastInspectionDate: "2025-11-01",
  citationsByInspection: [
    { date: "2025-11-01", count: 8 },
    { date: "2025-02-01", count: 6 },
  ],
  citationsByYear: { 2025: 14 },
});
assert.equal(oneYear, "Harbor House, Napa — 14 citations (2025)");
assert.doesNotMatch(oneYear, /inspected Nov 2025/);

const txZero = buildFacilityTitle({
  name: "Sample Home",
  stateName: "Texas",
  stateCode: "TX",
  city: "Houston",
  citationCount: 0,
  inspectionCount: 2,
  lastInspectionDate: "2025-03-01",
  citationsByInspection: [],
  citationsByYear: {},
});
assert.equal(txZero, "Sample Home, Houston — last inspected Mar 2025");
assert.doesNotMatch(txZero, /0 citations|no citations|clean record/i);

const caZero = buildFacilityTitle({
  name: "Quiet Home",
  stateName: "California",
  stateCode: "CA",
  city: "Napa",
  citationCount: 0,
  inspectionCount: 4,
  lastInspectionDate: "2026-07-24",
});
assert.equal(caZero, "Quiet Home, CA | State inspection records");
assert.doesNotMatch(caZero, /no citations/i);

const longRecords = buildFacilityTitle({
  name: "The Very Long Named Residential Home of Northern California Valley Oaks",
  stateName: "California",
  stateCode: "CA",
  city: "Sacramento",
  citationCount: 4,
  inspectionCount: 2,
  lastInspectionDate: "2026-01-01",
  citationsByInspection: [
    { date: "2026-01-01", count: 2 },
    { date: "2024-06-01", count: 2 },
  ],
  citationsByYear: { 2026: 2, 2024: 2 },
});
assert.ok(longRecords.length <= 70, longRecords);
assert.ok(longRecords.endsWith("…"), longRecords);
assert.doesNotMatch(longRecords, /citations/);

const caBreakdown = assembleTitleCitations("CA", [{ date: "2026-07-01", count: 3 }], ["2026-01-01"]);
assert.equal(caBreakdown?.citationsByInspection.length, 1);
assert.equal(caBreakdown?.citationsByYear[2026], 3);
const waBreakdown = assembleTitleCitations("WA", [{ date: "2026-07-01", count: 3 }], ["2025-01-01"]);
assert.equal(waBreakdown?.citationsByInspection.length, 2);
assert.equal(waBreakdown?.citationsByYear[2026], 3);
assert.equal(waBreakdown?.citationsByYear[2025], 1);
assert.equal(assembleTitleCitations("CA", null, []), null);
assert.equal(assembleTitleCitations("WA", [], null), null);

const sampleSnap = {
  peer_set: { n: 12 },
  grade: { letter: "A−", composite_percentile: 85 },
  metrics: {
    severity: { value: 0.4, percentile: 70, peer_median: 0.5 },
    repeats: { value: 0.1, percentile: 40, peer_median: 0.2 },
    frequency: { value: 1.2, percentile: 55, peer_median: 1.0 },
  },
};
const sampleFields = comparisonFieldsFromSnapshot(sampleSnap);
const samplePayload = {
  id: "1",
  name: "Harbor House",
  city: "Napa",
  state_code: "CA",
  slug: "harbor-house",
  city_slug: "napa",
  care_category: "alf_memory_care" as const,
  ...sampleFields,
};
const sampleJson = JSON.stringify(samplePayload);
assert.equal(sampleJson.includes('"grade"'), false);
assert.equal(sampleJson.includes('"composite"'), false);
assert.equal(sampleJson.includes('"percentile"'), false);
assert.equal(/_pct"/.test(sampleJson), false);
assert.equal(sampleFields.severityValue, 0.4);
assert.equal(sampleFields.severityPeerMedian, 0.5);
assert.equal(sampleFields.peerFigureMissing, false);
const sampleHtml = renderToStaticMarkup(createElement(HomeSampleFacilityCard, { facility: samplePayload }));
assert.match(sampleHtml, /Weighted citations per bed: 0\.40/);
assert.match(sampleHtml, /peer median of 0\.50 \(CDSS, 36 months\)/);
assert.doesNotMatch(sampleHtml, /No peer comparison/);

const thinSnap = {
  peer_set: { n: 4 },
  grade: { letter: "B", composite_percentile: 10 },
  metrics: {
    severity: { value: 1, percentile: null, peer_median: 1 },
    repeats: { value: 0, percentile: 100, peer_median: 0 },
    frequency: { value: 1, percentile: 50, peer_median: 1 },
  },
};
const thinFields = comparisonFieldsFromSnapshot(thinSnap);
const thinJson = JSON.stringify(thinFields);
assert.equal(thinJson.includes('"grade"'), false);
assert.equal(thinJson.includes('"percentile"'), false);
assert.equal(/_pct"/.test(thinJson), false);
assert.equal(thinFields.severityValue, null);
assert.equal(thinFields.peerFigureMissing, true);

function assertNoRankKeys(label: string, value: unknown) {
  const json = JSON.stringify(value);
  assert.equal(json.includes('"grade"'), false, label);
  assert.equal(json.includes('"composite"'), false, label);
  assert.equal(json.includes('"percentile"'), false, label);
  assert.equal(/_pct"/.test(json), false, label);
}

const profileSnap = {
  has_inspections: true,
  peer_set: { n: 12, fallback_level: 1, definition: "test" },
  grade: { letter: "A−", composite_percentile: 85 },
  sev_pct: 70,
  metrics: {
    severity: { value: 0.4, percentile: 70, peer_median: 0.5, sev_pct: 70 },
    repeats: { value: 0.1, percentile: null, peer_median: 0.2 },
    frequency: { value: 1.2, percentile: 55, peer_median: 1.0 },
    trajectory: { value: 0, percentile: 40, peer_median: 0 },
  },
  memory_care_metrics: {
    severity: { value: 0.2, percentile: 80, peer_median: 0.3 },
    repeats: { value: 0, percentile: 100, peer_median: 0 },
    frequency: { value: 1, percentile: 10, peer_median: 1 },
    trajectory: { value: 0, percentile: 40, peer_median: 0 },
  },
};
const publicSnap = snapshotForProfile(profileSnap);
assertNoRankKeys("facility snapshot", publicSnap);
assert.equal(publicSnap.metrics.severity.value, 0.4);
assert.equal(publicSnap.metrics.severity.peer_median, 0.5);
assert.equal(publicSnap.metrics.severity.figureMissing, false);
assert.equal(publicSnap.metrics.repeats.figureMissing, true);
assert.equal(publicSnap.memory_care_metrics.repeats.figureMissing, false);
assert.equal("percentile" in publicSnap.metrics.severity, false);
assert.equal("grade" in publicSnap, false);

const facilityProfile = {
  facility: { care_category: "alf_memory_care", beds: 20, state_code: "CA" },
  state: { code: "CA", name: "California", slug: "california" },
  cfg: { agencyLong: "CDSS CCLD", agencyShort: "CDSS", inspectionWindowMonths: 36 },
  inspections: [],
  totals: { inspections: 0 },
  hiddenOlderCount: 0,
  gateInspections: [],
  snapshot: publicSnap,
} as FacilityProfile;
const peerHtml = renderToStaticMarkup(
  createElement(FacilityPeerRank, { profile: facilityProfile }),
);
assert.match(peerHtml, /0\.40/);
assert.match(peerHtml, /No peer comparison/);
assert.doesNotMatch(peerHtml, /percentile|composite|\b70\b|A−|A-/);
assertNoRankKeys("peer section props", { profile: facilityProfile });

const facilityLd = buildLocalBusinessForFacility(
  {
    id: "00000000-0000-0000-0000-000000000001",
    name: "Harbor House",
    slug: "harbor-house",
    city: "Napa",
    city_slug: "napa",
    state_code: "CA",
    care_category: "alf_memory_care",
    beds: 40,
  } as unknown as Facility,
  { code: "CA", slug: "california", name: "California" },
  {
    canonicalUrl: "https://www.starlynncare.com/california/napa/harbor-house",
    extras: {
      citationCount: 4,
      inspectionCount: 2,
      lastInspectionDate: "2026-07-01",
      regulatorAbbr: "CDSS",
      severityValue: 0.4,
      severityPeerMedian: 0.5,
      windowMonths: 36,
    },
  },
);
assertNoRankKeys("facility json-ld", facilityLd);
const faqPairs = buildFacilityFaqPairs({
  ...faqInput("Harbor House", "CA"),
  severityValue: 0.4,
  severityPeerMedian: 0.5,
});
assertNoRankKeys("facility faq", faqPairs);

const percentileOnly = snapshotForProfile({
  composite_percentile: 91,
  severity_percentile: 40,
  metrics: {
    severity: { value: 1.1, composite_percentile: 40, peer_median: 2, percentile: 10 },
  },
});
assert.equal("composite_percentile" in percentileOnly, false);
assert.equal("severity_percentile" in percentileOnly, false);
assert.equal("composite_percentile" in percentileOnly.metrics.severity, false);
assert.equal("percentile" in percentileOnly.metrics.severity, false);
assert.equal(percentileOnly.metrics.severity.value, 1.1);
assert.equal(percentileOnly.metrics.severity.peer_median, 2);
assert.equal(percentileOnly.metrics.severity.figureMissing, false);
assert.notEqual(percentileOnly, null);

const covered = titleCitationRowsFromLoaded({
  countFailed: false,
  windowDeficiencyCount: 3,
  deficiencies: [
    { inspection_id: "a", code: "F880" },
    { inspection_id: "a", code: "F689" },
    { inspection_id: "b", code: null },
    { inspection_id: "b", code: "F0000" },
  ],
  inspections: [
    { id: "a", date: "2026-03-02" },
    { id: "b", date: "2025-11-01" },
  ],
});
assert.deepEqual(covered, [
  { date: "2026-03-02", count: 2 },
  { date: "2025-11-01", count: 1 },
]);
assert.equal(
  titleCitationRowsFromLoaded({
    countFailed: false,
    windowDeficiencyCount: 4,
    deficiencies: [{ inspection_id: "a", code: "F880" }],
    inspections: [{ id: "a", date: "2026-03-02" }],
  }),
  null,
);
assert.deepEqual(
  titleCitationRowsFromLoaded({
    countFailed: false,
    windowDeficiencyCount: 0,
    deficiencies: [],
    inspections: [],
  }),
  [],
);
assert.equal(
  titleCitationRowsFromLoaded({
    countFailed: true,
    windowDeficiencyCount: 0,
    deficiencies: [],
    inspections: [],
  }),
  null,
);

assert.equal(stateWithholdsWindowCitations("TX"), true);
assert.equal(stateWithholdsWindowCitations("texas"), true);
assert.equal(stateWithholdsWindowCitations("CA"), false);
assert.equal(visitAbsenceLabel("TX"), null);
assert.equal(timelineAbsenceLabel("TX"), null);
assert.equal(scopeGridAbsenceLabel("TX"), null);
assert.equal(listAbsenceLabel("texas"), null);
assert.equal(visitAbsenceLabel("CA"), "No findings");

const txAnswer = buildFacilityDirectAnswer({
  name: "Lone Star Home",
  city: "Austin",
  stateName: "Texas",
  stateCode: "TX",
  regulatorAbbr: "HHSC",
  licenseNumber: "123456",
  inspectionCount: 2,
  citationCount: 0,
  lastInspected: "Jan 2026",
  beds: 20,
});
assert.ok(txAnswer);
assert.match(txAnswer, /has not published a citation count/);
assert.doesNotMatch(txAnswer, /no citations|0 citations|clean record/i);

function recordFixture(stateCode: string, slug: string): FacilityProfile {
  return {
    facility: {
      state_code: stateCode,
      serves_memory_care: false,
      city_slug: "austin",
      slug: "lone-star",
      name: "Lone Star Home",
    },
    state: { slug, name: stateCode === "TX" ? "Texas" : "California", code: stateCode },
    memoryCareBasis: { kind: "none" },
    snapshot: { severity_measured: true },
    timeline: [
      { month: "2026-01", facilityScore: 0, peerMedianScore: 0, cited: false, isCurrent: true },
    ],
    scopeSeverityGrid: [],
    totals: {
      inspectionRows: 1,
      inspections: 1,
      deficiencies: 0,
      allTimeDeficiencies: 0,
      olderCitation: false,
      lastCitationAllTime: null,
      earliestInspectionDate: "2024-01-15",
    },
    cfg: {
      scopeSeverityScale: "cms",
      timelineWindowMonths: 24,
      agencyShort: stateCode === "TX" ? "HHSC" : "CDSS",
      agencyLong: stateCode === "TX" ? "Texas HHSC" : "CDSS",
      formatSeverityTag: () => null,
    },
    inspections: [
      {
        id: "insp-1",
        inspection_date: "2026-01-15",
        datePrecision: "day",
        is_complaint: false,
        inspection_type: "annual",
        source_agency: stateCode === "TX" ? "HHSC" : "CDSS",
        raw_data: {},
      },
    ],
    deficienciesByInspection: new Map(),
    olderWindowVisits: 0,
  } as unknown as FacilityProfile;
}

const txRecordHtml = renderToStaticMarkup(
  createElement(FacilityRecord, { profile: recordFixture("TX", "texas") }),
);
assert.match(txRecordHtml, /has not published a citation count/);
assert.doesNotMatch(txRecordHtml, /No findings/);
assert.doesNotMatch(txRecordHtml, /No citation activity/);
assert.doesNotMatch(txRecordHtml, /no citations|0 citations|clean record/i);
assert.doesNotMatch(txRecordHtml, /text-grade-a/);

const caRecordHtml = renderToStaticMarkup(
  createElement(FacilityRecord, { profile: recordFixture("CA", "california") }),
);
assert.match(caRecordHtml, /No findings/);
assert.match(caRecordHtml, /No citation activity in this window/);
assert.match(caRecordHtml, /No findings in the last 36 months/);
assert.doesNotMatch(caRecordHtml, /text-grade-a/);

const txCard = {
  id: "tx-1",
  name: "Lone Star Home",
  slug: "lone-star",
  city_slug: "austin",
  state_slug: "texas",
  city: "Austin",
  beds: 20,
  total_citations: 0,
  serious_citations: 0,
  inspections: 3,
  care_category: "alf_general",
} as ShortlistItem;
const txBadge = renderToStaticMarkup(createElement(TrustBadge, { item: txCard }));
assert.match(txBadge, /has not published a citation count/);
assert.doesNotMatch(txBadge, /No citations on file|no citations|0 citations|clean record/i);
assert.doesNotMatch(txBadge, /4a7a50/);

const caBadge = renderToStaticMarkup(
  createElement(TrustBadge, { item: { ...txCard, state_slug: "california" } }),
);
assert.match(caBadge, /No citations on file \(all years\)/);
assert.match(caBadge, /text-ink-3/);
assert.doesNotMatch(caBadge, /4a7a50|text-grade-a/);

console.log("facility SERP checks passed");

function faqInput(name: string, stateCode: string) {
  const stateName = stateCode === "OR" ? "Oregon" : stateCode === "CA" ? "California" : stateCode === "PA" ? "Pennsylvania" : "Washington";
  return {
    facilityName: name,
    stateName,
    stateCode,
    pageUrl: "https://www.starlynncare.com/example",
    inspectionCount: 1,
    deficiencyCount: 0,
    countsCoverThreeYears: true,
    lastInspectionDate: "2026-01-01",
    lastInspectionType: "annual",
    lastInspectionIsComplaint: false,
    seriousFindings: [],
    percentile: null,
    memoryCareLabel: null,
    licenseNumber: "1",
    licenseUrl: null,
    regulatorName: "State regulator",
    regulatorAbbr: "DHS",
  };
}
