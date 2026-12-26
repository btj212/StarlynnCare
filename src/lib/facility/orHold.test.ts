/**
 * Why these checks exist:
 * Oregon null-code deficiency rows were attached to the wrong visit. Until
 * they are deleted, an Oregon page must not count them, must not read a
 * missing count as a clean record, and must not print peer-comparison
 * numbers. Every other state keeps the previous sentences, including Texas.
 *
 * Run: npx tsx src/lib/facility/orHold.test.ts
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createElement, type ReactElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { execSync } from "node:child_process";
import { CityHomeIndex } from "@/components/facility/CityHomeIndex";
import { FacilityListView, type ListFacility } from "@/components/facility/FacilityListClient";
import { HomeSampleFacilityCard } from "@/components/home/HomeSampleFacilityCard";
import {
  comparisonFieldsFromSnapshot,
  type HomeSampleFacility,
} from "@/components/home/homeSampleFacilityTypes";
import { MobileFacilityGradeCard } from "@/components/mobile/MobileFacilityGradeCard";
import { FacilityFullInspections } from "@/components/facility/profile/FacilityFullInspections";
import { FacilityRules, type SerializableRuleCard } from "@/components/facility/profile/FacilityRules";
import { InspectionSummary } from "@/components/facility/profile/InspectionSummary";
import { InspectionFullText, VisitHeading } from "@/components/facility/profile/inspectionBlocks";
import { OrRegulatoryActionsList, OrViolationsList } from "@/components/facility/profile/OrViolationsList";
import { lastVisitFindingSuffix, severeFindingRuleCode } from "@/components/facility/profile/FacilityHero";
import { CompareCard, TrustBadge } from "@/components/shortlist/CompareCard";
import { ShortlistProvider, type ShortlistItem } from "@/lib/shortlist/context";
import { cityDirectAnswer, cityGlanceStats, cityHubMetaDescription } from "@/lib/city-hub/copy";
import type { CityHubGlance } from "@/lib/city-hub/stats";
import { regionFromSlug, type Region } from "@/lib/regions";
import { stateFromSlug } from "@/lib/states";
import { summarizeCityHubSource } from "@/lib/regionsHubCount";
import type { CityHubSource } from "@/lib/city-hub/loadCityHubSource";
import { facilityListedInSitemap } from "@/lib/quality/gate";
import {
  citationCountPhrase,
  summarizeCitationWindow,
} from "@/lib/facility/citationWindow";
import {
  COUNTABLE_CITATION_OR_FILTER,
  isCountableCitation,
} from "@/lib/facility/countableCitation";
import {
  inspectionHasRealNarrative,
  type DeficiencyRow,
  type FacilityProfile,
  type InspectionRow,
} from "@/lib/facility/loadFacilityProfile";
import {
  citationRecordPhrase,
  listAbsenceLabel,
  stateWithholdsWindowCitations,
} from "@/lib/facility/pageCopy";
import { NO_PEER_COMPARISON } from "@/lib/facility/peerScore";
import { hideOrPeerMetrics, snapshotForProfile } from "@/lib/facility/snapshotPublic";
import { TEXAS_RECENT_RESULTS } from "@/lib/facility/texasRecord";
import {
  buildFacilityDescription,
  buildFacilityInspectionsDescription,
  inspectionTextPhrase,
  buildFacilityRecordSentence,
  buildFacilitySnippet,
  buildFacilityTitle,
  buildStateHubDescription,
} from "@/lib/seo/meta";
import { buildStateStatItems } from "@/lib/stateHubConfigs/types";
import { orStateConfig } from "@/lib/stateHubConfigs/or";
import { buildFacilityFaqPairs } from "@/lib/seo/schema";
import type { OrRegulatoryAction, OrViolation } from "@/lib/types";
import { formatInspectionRecord } from "@/lib/email/formatInspectionRecord";
import { caProfileConfig } from "@/lib/states/CA/profileConfig";
import { txProfileConfig } from "@/lib/states/TX/profileConfig";
import { waProfileConfig } from "@/lib/states/WA/profileConfig";
import { orProfileConfig } from "@/lib/states/OR/profileConfig";
import {
  OR_BANNED_PHRASES,
  OR_COUNTABLE_CITATION_OR_FILTER,
  OR_COUNTS_WITHHELD_LONG,
  OR_COUNTS_WITHHELD_SHORT,
  OR_INSPECTIONS_PAGE_SUMMARY,
  OR_LATER_REPORTS_NOTE,
  OR_REPORT_TEXT_NOT_LOADED,
  OR_VIOLATIONS_LOADED_LABEL,
  oregonViolationsLoadedDate,
  cityCountSignals,
  countableCitationOrFilterFor,
  formatOregonLoadedDate,
  isCountableCitationFor,
  isNeutralNoTextSummary,
  isOregon,
  omitOregonCitationStatItems,
  orHomeWithholdsCitationClaims,
  orTextHasRuleCode,
  orVisitStoredCountLine,
  withholdOregonCitationGlance,
} from "@/lib/facility/orHold";

function html(node: ReactElement): string {
  return renderToStaticMarkup(node);
}

function assertNoBanned(text: string, label: string): void {
  for (const phrase of OR_BANNED_PHRASES) {
    assert.equal(phrase.test(text), false, `${label} matched ${phrase}`);
  }
}

const NEUTRAL_FOUND =
  "This validation visit is in the Oregon Department of Human Services public file. The stored text does not include what the inspector found.";
const NEUTRAL_NONE =
  "This complaint investigation is in the Oregon Department of Human Services public file. The stored record does not include a written report for this visit.";
const REAL_SUMMARY =
  "The inspector found the medication cart unlocked during the afternoon medication pass and wrote a finding about the storage of controlled drugs in the medication room today.";

const listHome = (): ListFacility => ({
  id: "or-home",
  name: "Cedar House",
  city: "Portland",
  street: null,
  zip: null,
  city_slug: "portland",
  slug: "cedar-house",
  beds: 24,
  care_category: "alf_memory_care",
  photo_url: null,
  capacity_tier: "large",
  serves_memory_care: true,
  memory_care_disclosure_filed: false,
  inspections: 4,
  serious_citations: 0,
  total_citations: 0,
});

function listMarkup(stateSlug: string): string {
  return html(
    createElement(
      ShortlistProvider,
      null,
      createElement(FacilityListView, {
        facilities: [listHome()],
        stateSlug,
        regionName: stateSlug === "texas" ? "Houston" : "Portland",
        hiddenSmallCount: 0,
        urlQuery: "",
      }),
    ),
  );
}

const shortItem = (stateSlug: string): ShortlistItem => ({
  id: "or-home",
  name: "Cedar House",
  slug: "cedar-house",
  city_slug: "portland",
  state_slug: stateSlug,
  city: "Portland",
  beds: 24,
  total_citations: 0,
  serious_citations: 0,
  inspections: 4,
  care_category: "alf_memory_care",
});

function compareMarkup(stateSlug: string): string {
  return html(createElement(ShortlistProvider, null, createElement(CompareCard, { item: shortItem(stateSlug) })));
}

const peerSnap = {
  has_inspections: true,
  severity_measured: true,
  memory_care_severity_measured: true,
  peer_set: { n: 40, fallback_level: 0, definition: "test", layer: "overall" },
  memory_care_peer_set: { n: 12, fallback_level: 0, definition: "test", layer: "memory-care" },
  metrics: {
    severity: { value: 1.8, percentile: 30, peer_median: 0.4 },
    repeats: { value: 0.1, percentile: 50, peer_median: 0.1 },
    frequency: { value: 2.0, percentile: 40, peer_median: 1.5 },
    trajectory: { value: 0, percentile: 50, peer_median: 0 },
  },
  memory_care_metrics: {
    severity: { value: 0.9, percentile: 20, peer_median: 0.5 },
    repeats: { value: 0.2, percentile: 60, peer_median: 0.2 },
    frequency: { value: 1.1, percentile: 15, peer_median: 1.0 },
    trajectory: { value: 1, percentile: 70, peer_median: 0 },
  },
  trajectory_series: [{ x: 1 }],
  heatmap: [{ cell: 1 }],
};

console.log("orHold T1-T12");

// The section 4 strings are safe to print.
for (const text of [
  OR_COUNTS_WITHHELD_SHORT,
  OR_COUNTS_WITHHELD_LONG,
  orVisitStoredCountLine(3),
  orVisitStoredCountLine(0),
  orVisitStoredCountLine(null),
  OR_VIOLATIONS_LOADED_LABEL("June 15, 2026"),
  oregonViolationsLoadedDate("June 15, 2026"),
  OR_LATER_REPORTS_NOTE,
  OR_REPORT_TEXT_NOT_LOADED,
  NEUTRAL_FOUND,
  NEUTRAL_NONE,
]) {
  assertNoBanned(text, "section 4 constant");
}

assert.equal(isOregon("OR"), true);
assert.equal(isOregon(" or "), true);
assert.equal(isOregon("Oregon"), true);
assert.equal(isOregon(" Oregon "), true);
assert.equal(isOregon("oregon"), true);
assert.equal(isOregon("TX"), false);
assert.equal(isOregon("texas"), false);

// T5. Counting stays state-aware. isCountableCitation itself is unchanged.
assert.equal(isCountableCitation(null), true);
assert.equal(isCountableCitationFor("OR", null), false);
assert.equal(isCountableCitationFor("oregon", "   "), false);
assert.equal(isCountableCitationFor("OR", undefined), false);
assert.equal(countableCitationOrFilterFor("OR"), OR_COUNTABLE_CITATION_OR_FILTER);
assert.equal(
  OR_COUNTABLE_CITATION_OR_FILTER,
  "and(code.not.is.null,code.neq.C0010,code.neq.M9999,code.not.match.^[A-Z]0000$)",
);
for (const state of ["AZ", "CA", "PA", "TX", "az", "california"]) {
  assert.equal(isCountableCitationFor(state, null), true, state);
  assert.equal(isCountableCitationFor(state, "  "), true, state);
  assert.equal(countableCitationOrFilterFor(state), COUNTABLE_CITATION_OR_FILTER, state);
}
for (const state of ["OR", "AZ", "CA", "PA"]) {
  assert.equal(isCountableCitationFor(state, "F0000"), false, state);
  assert.equal(isCountableCitationFor(state, "C0010"), false, state);
  assert.equal(isCountableCitationFor(state, "M9999"), false, state);
  assert.equal(isCountableCitationFor(state, "F0582"), true, state);
}

const windowNull = summarizeCitationWindow({
  inspections: [{ id: "v", inspection_date: "2026-06-01", is_complaint: false, raw_data: {} }],
  deficiencies: [{ inspection_id: "v", code: null, class: null }],
  stateCode: "OR",
  today: "2026-12-14",
});
assert.equal(windowNull.citations, 0);
const windowAz = summarizeCitationWindow({
  inspections: [{ id: "v", inspection_date: "2026-06-01", is_complaint: false, raw_data: {} }],
  deficiencies: [{ inspection_id: "v", code: null, class: null }],
  stateCode: "AZ",
  today: "2026-12-14",
});
assert.equal(windowAz.citations, 1);

// T7 withhold table.
for (const state of ["texas", "TX", "california", "CA", "AZ"]) {
  assert.equal(
    orHomeWithholdsCitationClaims({
      state,
      storedDeficiencyCount: 0,
      shownCitationRows: 0,
      hiddenAttachedRows: 5,
      violationRows: 3,
      actionRows: 1,
    }),
    false,
    state,
  );
}
const withheldInputs = [
  {},
  { storedDeficiencyCount: 0, shownCitationRows: 0, hiddenAttachedRows: 0, violationRows: 0, actionRows: 0 },
  { storedDeficiencyCount: 5, shownCitationRows: 5, hiddenAttachedRows: 0, violationRows: 0, actionRows: 0 },
  { storedDeficiencyCount: null, shownCitationRows: 0, hiddenAttachedRows: 0, violationRows: 0, actionRows: 0 },
];
for (const extra of withheldInputs) {
  assert.equal(orHomeWithholdsCitationClaims({ state: "OR", ...extra }), true);
  assert.equal(orHomeWithholdsCitationClaims({ state: " oregon ", ...extra }), true);
}
assert.equal(
  orHomeWithholdsCitationClaims(
    { state: "OR", hiddenAttachedRows: 1, storedDeficiencyCount: 0, shownCitationRows: 0, violationRows: 0, actionRows: 0 },
    true,
  ),
  true,
);
assert.equal(
  orHomeWithholdsCitationClaims(
    { state: "OR", storedDeficiencyCount: 5, shownCitationRows: 0, hiddenAttachedRows: 0, violationRows: 0, actionRows: 0 },
    true,
  ),
  true,
);
assert.equal(
  orHomeWithholdsCitationClaims(
    { state: "OR", storedDeficiencyCount: 0, shownCitationRows: 0, hiddenAttachedRows: 0, violationRows: 0, actionRows: 0 },
    true,
  ),
  false,
);
assert.equal(
  orHomeWithholdsCitationClaims(
    { state: "OR", storedDeficiencyCount: 0, shownCitationRows: 0, hiddenAttachedRows: 0, violationRows: 1, actionRows: 0 },
    true,
  ),
  true,
);
assert.equal(
  orHomeWithholdsCitationClaims(
    { state: "OR", storedDeficiencyCount: 0, shownCitationRows: 0, hiddenAttachedRows: 0, violationRows: 0, actionRows: 2 },
    true,
  ),
  true,
);
assert.equal(orHomeWithholdsCitationClaims({ state: "OR" }, true), true);

// T8. Neutral summary is not stored inspector text.
assert.equal(isNeutralNoTextSummary(NEUTRAL_FOUND), true);
assert.equal(isNeutralNoTextSummary(`  ${NEUTRAL_NONE}  `), true);
assert.equal(isNeutralNoTextSummary(REAL_SUMMARY), false);
assert.equal(REAL_SUMMARY.length >= 120, true);
const longAllegation = "A".repeat(100);
type NarrativeInput = Parameters<typeof inspectionHasRealNarrative>[0];
type NarrativeDefs = Parameters<typeof inspectionHasRealNarrative>[1];
function narrativeRow(summary: string | null, raw: Record<string, unknown>): NarrativeInput {
  return { narrative_summary: summary, raw_data: raw } as NarrativeInput;
}
function allegationRow(description: string): NonNullable<NarrativeDefs> {
  return [{ code: null, description, inspector_narrative: null }] as NonNullable<NarrativeDefs>;
}
assert.equal(inspectionHasRealNarrative(narrativeRow(NEUTRAL_FOUND, {}), [], "OR"), false);
assert.equal(inspectionHasRealNarrative(narrativeRow(NEUTRAL_NONE, {}), [], "OR"), false);
assert.equal(inspectionHasRealNarrative(narrativeRow(REAL_SUMMARY, {}), [], "OR"), true);
assert.equal(inspectionHasRealNarrative(narrativeRow(null, {}), allegationRow(longAllegation), "OR"), false);
assert.equal(inspectionHasRealNarrative(narrativeRow(null, {}), allegationRow(longAllegation), "AZ"), true);
assert.equal(
  inspectionHasRealNarrative(narrativeRow(NEUTRAL_FOUND, { narrative: "N".repeat(120) }), [], "OR"),
  true,
);
assert.equal(
  inspectionHasRealNarrative(narrativeRow(REAL_SUMMARY, {}), allegationRow(longAllegation)),
  true,
);
assert.equal(inspectionHasRealNarrative(narrativeRow(null, {}), allegationRow(longAllegation)), true);

// T10. Phrases and meta.
for (const inspectionCount of [0, 1, 4]) {
  const phrase = citationRecordPhrase({
    stateCode: "OR",
    regulatorAbbr: "ODHS",
    windowCount: 0,
    inspectionCount,
    heldCount: 0,
  });
  assert.equal(phrase, OR_COUNTS_WITHHELD_LONG);
  assertNoBanned(phrase, "citationRecordPhrase");
}
const countPhrase = citationCountPhrase({
  count: 0,
  agencyShort: "ODHS",
  window: "profile",
  stateCode: "oregon",
});
assert.equal(countPhrase.toLowerCase().includes(["no", "citations"].join(" ")), false);
assert.equal(countPhrase, OR_COUNTS_WITHHELD_LONG);

const title = buildFacilityTitle({
  name: "Cedar House",
  stateName: "Oregon",
  city: "Portland",
  citationCount: 0,
  inspectionCount: 4,
  stateCode: "OR",
  lastInspectionDate: "2026-06-01",
});
const titled = buildFacilityTitle({
  name: "Cedar House",
  stateName: "Oregon",
  city: "Portland",
  citationCount: 6,
  inspectionCount: 4,
  stateCode: "OR",
  lastInspectionDate: "2026-06-01",
});
const description = buildFacilityDescription({
  name: "Cedar House",
  city: "Portland",
  stateName: "Oregon",
  stateCode: "OR",
  agency: "OR DHS",
  inspectionCount: 4,
  citationCount: 0,
  lastInspected: "June 2026",
  heldCount: 0,
  inspectionRows: 4,
});
assert.ok(description);
const orHubLocked = buildStateHubDescription({
  stateCode: "OR",
  stateName: "Oregon",
  regulatorAbbr: "OR DHS",
  facilityCount: 5,
  severeCount: 0,
});
const orHubShown = buildStateHubDescription({
  stateCode: "OR",
  stateName: "Oregon",
  regulatorAbbr: "OR DHS",
  facilityCount: 5,
  severeCount: 0,
  omitSevereCount: true,
});
assert.ok(orHubLocked);
assert.ok(orHubShown);
assert.match(orHubLocked, /severe deficienc/);
assert.equal(/severe/i.test(orHubShown), false);
assertNoBanned(`${title}\n${titled}\n${description}\n${orHubShown}`, "meta");
const recordSentence = buildFacilityRecordSentence({
  citationCount: 0,
  inspectionCount: 4,
  lastInspected: "Mar 2026",
  regulatorAbbr: "OR DHS",
  licenseNumber: "50R403",
  stateCode: "OR",
});
const proseSnippet = buildFacilitySnippet({
  facilityName: "Cedar House",
  stateName: "Oregon",
  stateCode: "OR",
  percentile: null,
  citationCount: 7,
  inspectionCount: 4,
  lastInspectionDate: "2026-03-01",
  lastInspected: "Mar 2026",
  variant: "prose",
});
const otherDescription = buildFacilityDescription({
  name: "Willow House",
  city: "Eugene",
  stateName: "Oregon",
  stateCode: "OR",
  agency: "OR DHS",
  inspectionCount: 2,
  citationCount: 7,
  lastInspected: "April 2026",
  heldCount: 0,
  inspectionRows: 2,
});
assert.ok(description);
assert.ok(recordSentence);
assert.ok(otherDescription);
for (const text of [description, otherDescription, recordSentence, proseSnippet]) {
  assert.equal(text.includes(".,"), false, text);
  assert.equal(text.includes(".;"), false, text);
  assertNoBanned(text, "oregon meta punctuation");
}
assert.notEqual(description.slice(0, 80), otherDescription.slice(0, 80));
assert.equal(description.startsWith("Cedar House in Portland"), true);
assert.equal(otherDescription.startsWith("Willow House in Eugene"), true);
assert.equal(recordSentence.startsWith(OR_COUNTS_WITHHELD_SHORT.replace(/\.$/, "")), true);
assert.equal(proseSnippet.includes(OR_COUNTS_WITHHELD_SHORT.replace(/\.$/, "")), true);

const olderOr = buildFacilityDescription({
  name: "Cedar House",
  city: "Portland",
  stateName: "Oregon",
  stateCode: "OR",
  agency: "OR DHS",
  inspectionCount: 0,
  citationCount: 0,
  lastInspected: "March 2020",
  recordsHeld: "older",
  inspectionRows: 2,
});
assert.equal(olderOr.includes(OR_COUNTS_WITHHELD_LONG), false);
assert.equal(olderOr.includes(OR_COUNTS_WITHHELD_SHORT), true);
assert.equal(/\bCited\b/.test(olderOr), false);
const olderCa = buildFacilityDescription({
  name: "Cedar House",
  city: "Sacramento",
  stateName: "California",
  stateCode: "CA",
  agency: "CDSS",
  inspectionCount: 0,
  citationCount: 0,
  lastInspected: "March 2020",
  recordsHeld: "older",
  inspectionRows: 2,
});
const olderTx = buildFacilityDescription({
  name: "Cedar House",
  city: "Austin",
  stateName: "Texas",
  stateCode: "TX",
  agency: "HHSC",
  inspectionCount: 0,
  citationCount: 0,
  lastInspected: "March 2020",
  recordsHeld: "older",
  inspectionRows: 2,
});
const olderWa = buildFacilityDescription({
  name: "Cedar House",
  city: "Seattle",
  stateName: "Washington",
  stateCode: "WA",
  agency: "DSHS",
  inspectionCount: 0,
  citationCount: 0,
  lastInspected: "March 2020",
  recordsHeld: "older",
  inspectionRows: 2,
});
assert.equal(
  olderCa,
  "No inspections in the last 3 years. Last inspected March 2020. View the full inspection record on StarlynnCare.",
);
assert.equal(
  olderWa,
  "No inspections in the last 3 years. Last inspected March 2020. View the full inspection record on StarlynnCare.",
);
assert.equal(olderTx.includes(OR_COUNTS_WITHHELD_SHORT), false);
assert.equal(olderTx.includes(OR_COUNTS_WITHHELD_LONG), false);
assert.equal(olderTx.startsWith("Texas"), true);
assert.equal(olderTx.includes("March 2020"), true);

const inspectionsLegacy =
  "Full CDSS inspection reports for Cedar House in Sacramento — every citation in the last three years, in the inspector's words. For the home's summary, costs, and nearby comparisons, open the profile.";
assert.equal(
  buildFacilityInspectionsDescription({
    name: "Cedar House",
    city: "Sacramento",
    stateName: "California",
    agencyShort: "CDSS",
    stateCode: "CA",
  }),
  inspectionsLegacy,
);
assert.equal(
  buildFacilityInspectionsDescription({
    name: "Cedar House",
    city: "Austin",
    stateName: "Texas",
    agencyShort: "HHSC",
    stateCode: "TX",
  }),
  // Texas stores no inspector text, so the description must not promise it.
  inspectionsLegacy
    .replace("CDSS", "HHSC")
    .replace("Sacramento", "Austin")
    .replace("in the inspector's words", "with the rule cited and a link to the state's report"),
);
// Illinois visits name the rule and mostly have no report to link to.
assert.equal(inspectionTextPhrase("IL"), "with the rule cited");
// A nursing home's rows are CMS tag statements, even where the state's own rows are verbatim.
assert.equal(inspectionTextPhrase("PA"), "in the inspector's words");
assert.equal(inspectionTextPhrase("PA", true), "with the federal rule cited");
// Washington citation text is our summary of the state PDF (2026-12-16 audit).
assert.match(
  buildFacilityInspectionsDescription({
    name: "Cedar House",
    city: "Seattle",
    stateName: "Washington",
    agencyShort: "DSHS",
    stateCode: "WA",
  }),
  /summarized from the state's reports, with links to the originals/,
);
assert.equal(
  buildFacilityInspectionsDescription({
    name: "Cedar House",
    city: "Seattle",
    stateName: "Washington",
    agencyShort: "DSHS",
    stateCode: "WA",
  }),
  inspectionsLegacy
    .replace("CDSS", "DSHS")
    .replace("Sacramento", "Seattle")
    .replace("in the inspector's words", "summarized from the state's reports, with links to the originals"),
);
const orInspectionsMeta = buildFacilityInspectionsDescription({
  name: "Cedar House",
  city: "Portland",
  stateName: "Oregon",
  agencyShort: "OR-DHS",
  stateCode: "OR",
});
assert.equal(orInspectionsMeta.includes("every citation"), false);
assert.equal(orInspectionsMeta.includes("nearby comparisons"), false);
assert.equal(orInspectionsMeta.includes(OR_INSPECTIONS_PAGE_SUMMARY), true);
assert.equal(/\bCited\b/.test(orInspectionsMeta), false);
assertNoBanned(orInspectionsMeta, "oregon inspections meta");
const hubStats = {
  facilities: 10,
  inspections: 4,
  severeCitations: 0,
  lastRefreshed: null,
  firstPublishedAt: null,
};
assert.equal(
  buildStateStatItems(hubStats, orStateConfig).some((item) => /severe/i.test(item.label)),
  false,
);
assert.equal(
  buildStateStatItems(hubStats, { ...orStateConfig, stateCode: "CA", stateSlug: "california", stateName: "California" }).some(
    (item) => /severe/i.test(item.label),
  ),
  true,
);
assert.equal(title.includes("citation"), false);
assert.equal(titled.includes("citation"), false);

const faqs = buildFacilityFaqPairs({
  facilityName: "Cedar House",
  stateName: "Oregon",
  stateCode: "OR",
  pageUrl: "https://www.starlynncare.com/oregon/portland/cedar-house",
  inspectionCount: 4,
  deficiencyCount: 0,
  heldCount: 0,
  countsCoverThreeYears: true,
  lastInspectionDate: "2026-06-01",
  lastInspectionType: "routine",
  lastInspectionIsComplaint: false,
  seriousFindings: [],
  severityValue: 1.8,
  severityPeerMedian: 0.4,
  peerWindowMonths: 36,
  inspectionRows: 4,
  beds: 24,
  memoryCareLabel: "memory care",
  memoryCareRecorded: true,
  servesMemoryCare: true,
  licenseNumber: "50R000",
  licenseUrl: null,
  regulatorName: "Oregon Department of Human Services",
  regulatorAbbr: "ODHS",
});
const faqText = JSON.stringify(faqs);
assertNoBanned(faqText, "json-ld");
assert.equal(faqText.includes(OR_COUNTS_WITHHELD_LONG), true);
assert.equal(faqText.includes("1.80"), false);
assert.equal(faqText.includes("0.40"), false);

// T1. A profile whose only rows are null-code allegations.
const allegation = "The portal said a resident left the building unsupervised during the evening shift.";
const profileMarkup = html(
  createElement(FacilityFullInspections, {
    profile: {
      orCitationClaimsWithheld: true,
      inspections: [
        {
          id: "visit-1",
          inspection_date: "2026-06-01",
          inspection_type: "routine",
          is_complaint: false,
          total_deficiency_count: 4,
          narrative_summary: NEUTRAL_FOUND,
          source_url: null,
          raw_data: {},
        },
      ],
      deficienciesByInspection: new Map([
        [
          "visit-1",
          [
            {
              id: "d1",
              inspection_id: "visit-1",
              class: null,
              code: null,
              severity: null,
              description: allegation,
              inspector_narrative: null,
            },
          ],
        ],
      ]),
      totals: { inspections: 1, deficiencies: 0, typeA: 0, inspectionRows: 1 },
      hiddenOlderCount: 0,
      oldestHiddenYear: null,
      hasRealInspectionText: false,
      olderWindowVisits: 0,
      windowComplaints: 0,
      cfg: { formatSeverityTag: () => null, regulatorPortalUrl: null, code: "OR" },
      facility: {
        id: "home",
        name: "Cedar House",
        state_code: "OR",
        city_slug: "portland",
        slug: "cedar-house",
      },
      state: { slug: "oregon" },
    } as unknown as FacilityProfile,
  }),
);
assert.equal(profileMarkup.includes(allegation), false);
assert.equal(profileMarkup.includes(orVisitStoredCountLine(4)), true);
assert.equal(profileMarkup.includes(OR_COUNTS_WITHHELD_SHORT), true);
assertNoBanned(profileMarkup, "T1 profile");

// T2. Nothing to show about violations.
const emptyViolations = html(createElement(OrViolationsList, { rows: [] }));
assert.equal(emptyViolations, "");
assertNoBanned(`${OR_COUNTS_WITHHELD_LONG}${emptyViolations}`, "T2");
assert.equal(/violation/i.test(emptyViolations), false);

// T3. Stored count, never a printed zero.
const stored = orVisitStoredCountLine(2);
assert.equal(stored, "The state recorded 2 deficiencies for this visit. The text is not loaded.");
assert.equal(orVisitStoredCountLine(0).includes("0"), false);
assert.equal(orVisitStoredCountLine(null), "Text for this visit is not loaded.");

// T4. Portal rows, full findings, no invented allegation.
const findings = "F".repeat(30000);
const loadedAt = "2026-06-15T20:00:00.000Z";
const rows: OrViolation[] = [
  {
    facility_id: "home",
    report_number: "R-NULL",
    violation_date: "2026-05-01",
    violation_type: "Care",
    level: 2,
    level_text: "Level 2",
    allegation: null,
    result: "Cited",
    rules_violated: "411-054",
    rule_codes: null,
    findings: "Short finding.",
    detail_status: "loaded",
    loaded_at: loadedAt,
  },
  {
    facility_id: "home",
    report_number: "R-LONG",
    violation_date: "2026-04-01",
    violation_type: "Staffing",
    level: 1,
    level_text: null,
    allegation: "A resident missed a scheduled meal.",
    result: null,
    rules_violated: null,
    rule_codes: "411-054-0025",
    findings,
    detail_status: "loaded",
    loaded_at: "2026-06-01T12:00:00.000Z",
  },
];
const violationMarkup = html(createElement(OrViolationsList, { rows }));
assert.equal(violationMarkup.includes("R-NULL"), true);
assert.equal(violationMarkup.includes("R-LONG"), true);
assert.equal(violationMarkup.split("R-NULL").length - 1, 1);
assert.equal(violationMarkup.split("R-LONG").length - 1, 1);
assert.equal(violationMarkup.includes("A resident missed a scheduled meal."), true);
const allegationLabels = violationMarkup.split("Allegation").length - 1;
assert.equal(allegationLabels, 1);
assert.equal(violationMarkup.includes(findings), true);
assert.equal(violationMarkup.length > findings.length, true);
assert.equal(violationMarkup.includes("full-record"), false);
const loadedDate = formatOregonLoadedDate(loadedAt);
assert.equal(violationMarkup.includes(oregonViolationsLoadedDate(loadedDate)), true);
assert.equal(
  OR_VIOLATIONS_LOADED_LABEL(loadedDate),
  `${oregonViolationsLoadedDate(loadedDate)} ${OR_LATER_REPORTS_NOTE}`,
);
const reportCount = "2 violation reports";
const countAt = violationMarkup.indexOf(reportCount);
const noteAt = violationMarkup.indexOf(OR_LATER_REPORTS_NOTE);
assert.ok(countAt >= 0);
assert.ok(noteAt > countAt);
assert.match(violationMarkup, /2 violation reports[\s\S]{0,500}Later reports may not be included\./);
assertNoBanned(violationMarkup, "T4");
const missingFindings = html(
  createElement(OrViolationsList, {
    rows: [
      { ...rows[0], findings: null, report_number: "R-BLANK" },
      { ...rows[0], findings: "   ", report_number: "R-SPACE" },
    ],
  }),
);
assert.equal(missingFindings.split(OR_REPORT_TEXT_NOT_LOADED).length - 1, 2);
assert.match(missingFindings, /2 violation reports[\s\S]{0,500}Later reports may not be included\./);
assertNoBanned(missingFindings, "T4 missing findings");
assert.equal(violationMarkup.includes("Cited"), false);
assert.equal(violationMarkup.includes("411-054"), false);
assert.equal(violationMarkup.includes("2026-05-01"), true);
assert.equal(violationMarkup.includes("Care"), true);
assert.equal(missingFindings.includes("Cited"), false);
assert.equal(missingFindings.includes("411-054"), false);
assert.equal(missingFindings.includes(OR_REPORT_TEXT_NOT_LOADED), true);

const zeroRows: OrViolation[] = [
  {
    facility_id: "home",
    report_number: "R-ZERO",
    violation_date: "2026-01-15",
    violation_type: "Routine",
    level: null,
    level_text: null,
    allegation: null,
    result: null,
    rules_violated: null,
    rule_codes: null,
    findings: null,
    detail_status: "missing",
    loaded_at: loadedAt,
  },
];
const zeroMarkup = html(createElement(OrViolationsList, { rows: zeroRows }));
assert.equal(zeroMarkup.includes("Cited"), false);
assert.equal(/\bOAR\b/.test(zeroMarkup), false);
assert.equal(zeroMarkup.includes("2026-01-15"), true);
assert.equal(zeroMarkup.includes("Routine"), true);
assert.equal(zeroMarkup.includes(OR_REPORT_TEXT_NOT_LOADED), true);

const actionRows: OrRegulatoryAction[] = [
  {
    facility_id: "home",
    reference_number: "A-1",
    sanction_number: null,
    action_type: "Civil penalty",
    allegation: null,
    effective_date: "2026-03-01",
    end_date: null,
    description: null,
    rules_violated: "OAR 411-054-0025",
    findings: null,
    detail_status: "missing",
    loaded_at: loadedAt,
  },
];
const actionMarkup = html(createElement(OrRegulatoryActionsList, { rows: actionRows }));
assert.equal(actionMarkup.includes("Cited"), false);
assert.equal(actionMarkup.includes("OAR"), false);
assert.equal(actionMarkup.includes("411-054"), false);
assert.equal(actionMarkup.includes("2026-03-01"), true);
assert.equal(actionMarkup.includes("Civil penalty"), true);
assert.equal(actionMarkup.includes(OR_REPORT_TEXT_NOT_LOADED), true);
assertNoBanned(actionMarkup, "oregon actions");

function codedVisit(opts: {
  stateCode: string;
  cfg: FacilityProfile["cfg"];
  claimsWithheld: boolean;
  storedCount: number;
  code: string | null;
  className: string | null;
}): string {
  const defs =
    opts.code == null && opts.className == null
      ? []
      : [
          {
            id: "d1",
            inspection_id: "visit-1",
            class: opts.className,
            code: opts.code,
            severity: null,
            description: "The inspector wrote a finding.",
            inspector_narrative: null,
          },
        ];
  return html(
    createElement(FacilityFullInspections, {
      profile: {
        orCitationClaimsWithheld: opts.claimsWithheld,
        inspections: [
          {
            id: "visit-1",
            inspection_date: "2026-06-01",
            inspection_type: "routine",
            is_complaint: false,
            total_deficiency_count: opts.storedCount,
            narrative_summary: null,
            source_url: null,
            raw_data: {},
          },
        ],
        deficienciesByInspection: new Map([["visit-1", defs]]),
        totals: { inspections: 1, deficiencies: opts.storedCount, typeA: 0, inspectionRows: 1 },
        hiddenOlderCount: 0,
        oldestHiddenYear: null,
        hasRealInspectionText: true,
        olderWindowVisits: 0,
        windowComplaints: 0,
        cfg: opts.cfg,
        facility: {
          id: "home",
          name: "Cedar House",
          state_code: opts.stateCode,
          city_slug: "portland",
          slug: "cedar-house",
        },
        state: { slug: "state" },
      } as unknown as FacilityProfile,
    }),
  );
}

const visitInsp = {
  id: "visit-1",
  inspection_date: "2026-06-01",
  inspection_type: "routine",
  is_complaint: false,
  total_deficiency_count: 2,
  narrative_summary: null,
  source_url: null,
  raw_data: {},
};
const visitDefs = [
  {
    id: "d1",
    inspection_id: "visit-1",
    class: "Type A",
    code: "87468",
    severity: null,
    description: "The inspector wrote a finding.",
    inspector_narrative: null,
  },
  {
    id: "d2",
    inspection_id: "visit-1",
    class: null,
    code: "V0142",
    severity: null,
    description: "A second finding.",
    inspector_narrative: null,
  },
];

function reportText(cfg: FacilityProfile["cfg"], hideRuleCodes?: boolean): string {
  return html(
    createElement(InspectionFullText, {
      insp: visitInsp as InspectionRow,
      defs: visitDefs as DeficiencyRow[],
      cfg,
      ...(hideRuleCodes == null ? {} : { hideRuleCodes }),
    }),
  );
}

const caReport = reportText(caProfileConfig);
assert.equal(caReport, reportText(caProfileConfig, false));
assert.equal(caReport.includes("22 CCR §87468"), true);
assert.equal(caReport.includes("Type A"), true);
assert.equal(caReport.includes("Verbatim citation text"), true);
assert.equal(caReport.includes("The inspector wrote a finding."), true);
const txReport = reportText(txProfileConfig);
assert.equal(txReport, reportText(txProfileConfig, false));
assert.equal(txReport.includes("26 TAC §87468"), true);
assert.equal(txReport.includes("Verbatim citation text"), true);
assert.equal(txReport.includes("The inspector wrote a finding."), true);
const waReport = reportText(waProfileConfig);
assert.equal(waReport, reportText(waProfileConfig, false));
assert.equal(waReport.includes("WAC §87468"), true);
assert.equal(waReport.includes("V0142"), true);
// A Washington row with no inspector narrative is our summary of the PDF.
assert.equal(waReport.includes("Verbatim citation text"), false);
assert.equal(waReport.includes("Summary of the citation, from the state report"), true);
assert.equal(waReport.includes("The inspector wrote a finding."), true);

const orReport = reportText(orProfileConfig, true);
assert.equal(orReport.includes("OAR"), false);
assert.equal(orReport.includes("87468"), false);
assert.equal(orReport.includes("V0142"), false);
assert.equal(orReport.includes("Cited"), false);
assert.equal(orReport.includes("Verbatim citation text"), false);
assert.equal(orReport.includes("The inspector wrote a finding."), false);
assert.equal(orReport.split(OR_REPORT_TEXT_NOT_LOADED).length - 1, 2);

const OREGON_RULE_TEXT = "OAR 411-050-0750(2)(j) Resident Records: Significant Events";
function oregonRuleReport(textIn: "description" | "inspector_narrative"): string {
  return html(
    createElement(InspectionFullText, {
      insp: visitInsp as InspectionRow,
      defs: [
        {
          id: "d-oar",
          inspection_id: "visit-1",
          class: null,
          code: "411-050-0750(2)(j)",
          severity: null,
          description: textIn === "description" ? OREGON_RULE_TEXT : null,
          inspector_narrative: textIn === "inspector_narrative" ? OREGON_RULE_TEXT : null,
        },
      ] as DeficiencyRow[],
      cfg: orProfileConfig,
      hideRuleCodes: true,
    }),
  );
}
for (const markup of [oregonRuleReport("description"), oregonRuleReport("inspector_narrative")]) {
  assert.equal(markup.includes("OAR"), false);
  assert.equal(markup.includes("411-"), false);
  assert.equal(markup.includes("0750"), false);
  assert.equal(markup.includes("Verbatim citation text"), false);
  assert.equal(markup.includes("Resident Records"), false);
  assert.equal(markup.includes("Significant Events"), false);
  assert.equal(markup.split(OR_REPORT_TEXT_NOT_LOADED).length - 1, 1);
}

const emailed = formatInspectionRecord({
  cfg: orProfileConfig,
  visits: [
    {
      id: "visit-1",
      inspectionDate: "2026-06-01",
      inspectionType: "routine",
      isComplaint: false,
      narrativeSummary: null,
      sourceUrl: null,
      raw: null,
    },
  ],
  findings: [
    {
      id: "d-oar",
      inspectionId: "visit-1",
      class: null,
      code: "411-050-0750(2)(j)",
      severity: null,
      scopeSeverityCode: null,
      immediateJeopardy: false,
      description: OREGON_RULE_TEXT,
      inspectorNarrative: null,
      stateSeverityRaw: null,
      isRepeat: false,
      planOfCorrection: null,
      civilMoneyPenalty: null,
      status: null,
    },
  ],
  olderVisitCount: 0,
  alerts: false,
  facilityUrl: "https://www.starlynncare.com/oregon/portland/cedar-house",
});
assert.equal(emailed.recentEventsText.includes("OAR"), false);
assert.equal(emailed.recentEventsText.includes("411-"), false);
assert.equal(emailed.recentEventsText.includes("0750"), false);
assert.equal(emailed.recentEventsText.includes("Verbatim citation text"), false);
assert.equal(emailed.recentEventsText.includes(OR_REPORT_TEXT_NOT_LOADED), true);
const caEmailed = formatInspectionRecord({
  cfg: caProfileConfig,
  visits: [
    {
      id: "visit-1",
      inspectionDate: "2026-06-01",
      inspectionType: "routine",
      isComplaint: false,
      narrativeSummary: null,
      sourceUrl: null,
      raw: null,
    },
  ],
  findings: [
    {
      id: "d1",
      inspectionId: "visit-1",
      class: "Type A",
      code: "87468",
      severity: null,
      scopeSeverityCode: null,
      immediateJeopardy: false,
      description: "The inspector wrote a finding.",
      inspectorNarrative: null,
      stateSeverityRaw: null,
      isRepeat: false,
      planOfCorrection: null,
      civilMoneyPenalty: null,
      status: null,
    },
  ],
  olderVisitCount: 0,
  alerts: false,
  facilityUrl: "https://www.starlynncare.com/california/sacramento/cedar-house",
});
assert.equal(caEmailed.recentEventsText.includes("22 CCR §87468"), true);
assert.equal(caEmailed.recentEventsText.includes("Verbatim citation text"), true);
assert.equal(caEmailed.recentEventsText.includes("The inspector wrote a finding."), true);

const orVisit = codedVisit({
  stateCode: "OR",
  cfg: orProfileConfig,
  claimsWithheld: true,
  storedCount: 2,
  code: "411-054-0025",
  className: "Level 2",
});
const orVisitZero = codedVisit({
  stateCode: "OR",
  cfg: orProfileConfig,
  claimsWithheld: true,
  storedCount: 0,
  code: null,
  className: null,
});
assert.equal(orVisit.includes("411-054"), false);
assert.equal(orVisit.includes("OAR"), false);
assert.equal(orVisit.includes("Cited"), false);
assert.equal(orVisitZero.includes("OAR"), false);
assert.equal(orVisitZero.includes("Cited"), false);
assert.equal(orVisit.includes(orVisitStoredCountLine(2)), true);
assert.equal(orVisitZero.includes(orVisitStoredCountLine(0)), true);

const caVisit = codedVisit({
  stateCode: "CA",
  cfg: caProfileConfig,
  claimsWithheld: false,
  storedCount: 1,
  code: "87468",
  className: "Type A",
});
const txVisit = codedVisit({
  stateCode: "TX",
  cfg: txProfileConfig,
  claimsWithheld: false,
  storedCount: 1,
  code: "553.41",
  className: "High",
});
const waVisit = codedVisit({
  stateCode: "WA",
  cfg: waProfileConfig,
  claimsWithheld: false,
  storedCount: 1,
  code: "388-78A",
  className: "Type B",
});
assert.equal(caVisit.includes("22 CCR §87468"), true);
assert.equal(caVisit.includes("Type A"), true);
assert.equal(txVisit.includes("26 TAC §553.41"), true);
assert.equal(txVisit.includes("High"), true);
assert.equal(waVisit.includes("WAC §388-78A"), true);
assert.equal(waVisit.includes("Type B"), true);

const ruleCard: SerializableRuleCard = {
  id: "meals",
  icon: "health",
  question: "How are meals served?",
  regCite: "OAR §411-054-0025",
  plain: "The home serves meals on a schedule.",
  ask: "What time is dinner?",
  citedDate: "2026-03-01",
};
const rulesShown = html(createElement(FacilityRules, { rulesCards: [ruleCard] }));
const rulesShownExplicit = html(
  createElement(FacilityRules, { rulesCards: [ruleCard], citationsWithheld: false }),
);
assert.equal(rulesShown, rulesShownExplicit);
assert.equal(rulesShown.includes("Cited Mar 2026"), true);
assert.equal(rulesShown.includes("OAR §411-054-0025"), true);
assert.equal(rulesShown.includes("has been cited for appear first"), true);
const rulesHidden = html(
  createElement(FacilityRules, { rulesCards: [ruleCard], citationsWithheld: true }),
);
assert.equal(rulesHidden.includes("Cited"), false);
assert.equal(rulesHidden.includes("OAR"), false);
assert.equal(rulesHidden.includes("411-054"), false);
assert.equal(rulesHidden.includes("has been cited"), false);
assert.equal(rulesHidden.includes("How are meals served?"), true);
assert.equal(rulesHidden.includes("State requirements in plain language, and a question to ask on tour."), true);

assert.equal(severeFindingRuleCode("OR", "OAR §", "411-054-0025"), "");
assert.equal(severeFindingRuleCode("CA", "22 CCR §", "87468"), " · 22 CCR §87468");
assert.equal(severeFindingRuleCode("TX", "26 TAC §", "553.41"), " · 26 TAC §553.41");
assert.equal(severeFindingRuleCode("WA", "WAC §", "388-78A"), " · WAC §388-78A");
assert.equal(severeFindingRuleCode("CA", "22 CCR §", null), "");
assert.equal(lastVisitFindingSuffix("OR", false, true), "");
assert.equal(lastVisitFindingSuffix("OR", false, false), "");
assert.equal(lastVisitFindingSuffix("CA", false, true), " · cited");
assert.equal(lastVisitFindingSuffix("WA", false, true), " · cited");
assert.equal(lastVisitFindingSuffix("TX", false, false), "");

// T6 and T7 surfaces.
const oregonList = listMarkup("oregon");
const oregonCodeList = listMarkup("OR");
const texasList = listMarkup("texas");
const oregonCompare = compareMarkup("oregon");
const texasCompare = compareMarkup("texas");
const indexMarkup = html(
  createElement(CityHomeIndex, {
    stateSlug: "oregon",
    regionName: "Portland",
    homes: [
      {
        id: "h",
        name: "Cedar House",
        slug: "cedar-house",
        city_slug: "portland",
        beds: 24,
        total_citations: 0,
        inspections: 4,
      },
    ],
  }),
);
assert.equal(oregonList.includes("No citations, all years"), false);
assert.equal(oregonList.includes("Has citations"), false);
assert.equal(oregonList.includes("By record"), false);
assert.equal(oregonList.includes("Citation counts on these cards are all years"), false);
assert.equal(oregonList.includes(OR_COUNTS_WITHHELD_SHORT), true);
assert.equal(oregonList.includes("No citations on file (all years)"), false);
assertNoBanned(oregonList, "oregon list");
assertNoBanned(oregonCodeList, "OR list");
assert.equal(oregonCodeList.includes(OR_COUNTS_WITHHELD_SHORT), true);
assert.equal(listAbsenceLabel("oregon"), null);
assert.equal(listAbsenceLabel("OR"), null);
assert.equal(listAbsenceLabel("texas"), null);
assert.equal(listAbsenceLabel("CA"), "No citations on file (all years)");

assert.equal(indexMarkup.includes("0 citations"), false);
assert.equal(indexMarkup.includes("citations (all years)"), false);
assert.equal(indexMarkup.includes("24 beds"), true);
assertNoBanned(indexMarkup, "city index");

assert.equal(oregonCompare.includes(OR_COUNTS_WITHHELD_SHORT), true);
assert.equal(oregonCompare.includes("Cited"), false);
assert.equal(oregonCompare.includes("OAR"), false);
assert.equal(indexMarkup.includes("Cited"), false);
assert.equal(indexMarkup.includes("OAR"), false);
assert.equal(oregonList.includes("Cited"), false);
assert.equal(oregonList.includes("OAR"), false);
assert.equal(oregonCompare.includes("No citations on file (all years)"), false);
assertNoBanned(oregonCompare, "compare");
const badge = html(createElement(TrustBadge, { item: shortItem("oregon") }));
assert.equal(badge.includes(OR_COUNTS_WITHHELD_SHORT), true);
assertNoBanned(badge, "trust badge");

// T7(h) and T11. Oregon never reaches the Texas null branch. Texas still does.
for (const markup of [oregonList, oregonCodeList, oregonCompare]) {
  assert.equal(/HHSC/i.test(markup), false);
  assert.equal(/has not published/i.test(markup), false);
}
assert.equal(texasList.includes("HHSC has not published a citation count for this home."), true);
assert.equal(texasCompare.includes("HHSC has not published a citation count for this home."), true);
assert.equal(stateWithholdsWindowCitations("oregon"), false);
assert.equal(stateWithholdsWindowCitations("OR"), false);
assert.equal(stateWithholdsWindowCitations("texas"), true);
const txPhrase = citationRecordPhrase({
  stateCode: "TX",
  regulatorAbbr: "HHSC",
  windowCount: 0,
  inspectionCount: 2,
  heldCount: 0,
});
assert.equal(txPhrase.includes("HHSC has not published a citation count for this home"), true);
assert.equal(
  citationRecordPhrase({
    stateCode: "TX",
    regulatorAbbr: "HHSC",
    windowCount: 0,
    inspectionCount: 0,
    heldCount: 0,
  }),
  TEXAS_RECENT_RESULTS,
);

const listSource = readFileSync(new URL("../../components/facility/FacilityListClient.tsx", import.meta.url), "utf8");
const compareSource = readFileSync(new URL("../../components/shortlist/CompareCard.tsx", import.meta.url), "utf8");
assert.ok(listSource.indexOf("orHomeWithholdsCitationClaims") < listSource.indexOf("if (!absence)"));
assert.ok(compareSource.indexOf("orHomeWithholdsCitationClaims") < compareSource.indexOf("if (!absence)"));
assert.equal(listSource.includes("stateWithholdsWindowCitations"), true);
assert.equal(/stateWithholdsWindowCitations\([^)]*oregon/i.test(listSource), false);

// T7(c) and T7(e). Listing stays. Displayed counts do not treat a null code as a citation.
function cityRegion(slug: string, name: string, stateSlug: string): Region {
  const state = stateFromSlug(stateSlug);
  assert.ok(state, stateSlug);
  return { slug, name, kind: "city", state, citySlugs: [slug] };
}
const portland = cityRegion("portland", "Portland", "oregon");
const oakland = cityRegion("oakland", "Oakland", "california");
const multnomah = regionFromSlug("oregon", "multnomah-county");
const sanFrancisco = regionFromSlug("california", "san-francisco");
assert.ok(multnomah);
assert.ok(sanFrancisco);
function hubSource(region: NonNullable<typeof portland>, code: string | null): CityHubSource {
  return {
    status: "ready",
    region,
    facilitiesSummaryOrder: [
      {
        id: "home-a",
        name: "Cedar House",
        beds: 20,
        serves_memory_care: true,
        updated_at: "2026-06-01T00:00:00.000Z",
        created_at: "2024-01-01T00:00:00.000Z",
      },
    ],
    facilitiesPageOrder: [],
    inspections: [{ id: "insp-1", facility_id: "home-a", inspection_date: "2026-06-01" }],
    deficiencies: [{ inspection_id: "insp-1", code, class: null, severity: null }],
    errors: [],
    degraded: false,
    servedStale: false,
    facilityError: null,
    extraError: null,
    inspectionError: null,
    deficiencyError: null,
  } as unknown as CityHubSource;
}
const orSummary = summarizeCityHubSource(hubSource(multnomah, null));
const listedByOldRule = [
  { id: "home-a", inspections: 1, deficiencyCount: 1 },
].filter((row) =>
  facilityListedInSitemap({
    stateCode: "OR",
    beds: 20,
    deficiencyCount: row.deficiencyCount,
    inspectionCount: row.inspections,
  }),
).length;
assert.equal(orSummary.withDeficiency, null);
assert.equal(orSummary.memoryCareWithCitation, null);
assert.equal(orSummary.indexableFacilityCount, listedByOldRule);
assert.equal(orSummary.indexableFacilityCount, 1);
const caSummary = summarizeCityHubSource(hubSource(sanFrancisco, null));
assert.equal(caSummary.withDeficiency, 1);
assert.notEqual(caSummary.withDeficiency, null);

const orSignals = cityCountSignals("OR", [
  { facilityId: "only-null", code: null },
  { facilityId: "only-null", code: "   " },
  { facilityId: "coded", code: "Z0142" },
]);
assert.equal(orSignals.anyDef.has("only-null"), true);
assert.equal(orSignals.displayedDef.has("only-null"), false);
assert.equal(orSignals.displayedDef.has("coded"), true);
assert.deepEqual(
  [...cityCountSignals("AZ", [{ facilityId: "az-null", code: null }]).displayedDef],
  ["az-null"],
);
assert.deepEqual(
  [...cityCountSignals("CA", [{ facilityId: "ca-null", code: "" }]).anyDef],
  [...cityCountSignals("CA", [{ facilityId: "ca-null", code: "" }]).displayedDef],
);

// T7(d) and T7(g). The page omits the citation sentence. The copy function, called as the locked tests call it, still has it.
const glance: CityHubGlance = {
  listedCount: 17,
  publishableCount: 17,
  excludedCount: 0,
  bedsTotal: 0,
  zipCount: 0,
  withCitation: 8,
  withCitationPct: 47,
  inspectionsLast12: 0,
  citationsLast12: 3,
  citationsPrior12: 0,
  citationsLast36: 0,
  seriousLast12: 0,
  homesWithSeriousLast12: 0,
  typeALast12: 0,
  homesWithTypeALast12: 0,
  newestInspection: null,
  severityMeasured: false,
  size: { lte6: 0, from7to10: 0, gte11: 17 },
  sdcCount: 0,
  pchCount: 0,
  alrCount: 0,
  dementiaLicenseCount: 0,
  ccrcCount: 0,
  topCitedLast12Name: null,
  topCitedLast12Count: 0,
};
const rawAnswer = cityDirectAnswer({
  region: portland,
  glance,
  regulatorAbbr: "OR DHS",
  listedPrice: null,
});
assert.match(rawAnswer.a, /8 of the 17 homes on this page/);
const hiddenGlance = withholdOregonCitationGlance("OR", glance);
const hiddenAnswer = cityDirectAnswer({
  region: portland,
  glance: hiddenGlance,
  regulatorAbbr: "OR DHS",
  listedPrice: null,
});
assert.equal(/have at least one citation on file/.test(hiddenAnswer.a), false);
assert.equal(/N \(|%\) have a/.test(hiddenAnswer.a), false);
assertNoBanned(hiddenAnswer.a, "city answer");
const hiddenStats = omitOregonCitationStatItems("oregon", cityGlanceStats(portland, hiddenGlance, "OR DHS"));
const statText = hiddenStats.map((item) => `${item.n} ${item.label}`).join("\n");
assert.equal(/citation/i.test(statText), false);
assert.equal(statText.includes("0%"), false);
assertNoBanned(statText, "city stats");
const caGlance = { ...glance, severityMeasured: true };
const caAnswer = cityDirectAnswer({
  region: oakland,
  glance: caGlance,
  regulatorAbbr: "CDSS",
  listedPrice: null,
});
const caUntouched = cityDirectAnswer({
  region: oakland,
  glance: withholdOregonCitationGlance("CA", caGlance),
  regulatorAbbr: "CDSS",
  listedPrice: null,
});
assert.equal(caAnswer.a, caUntouched.a);
const orMeta = cityHubMetaDescription({
  region: portland,
  listedCount: 17,
  withCitation: hiddenGlance.withCitation,
  regulatorAbbr: "OR DHS",
  memoryCareCount: 4,
});
assert.equal(/Oregon DHS citation on file/.test(orMeta), false);
assertNoBanned(orMeta, "city meta");

// T9. Peer numbers hide only when the caller passes Oregon.
const untouched = snapshotForProfile(peerSnap);
const california = snapshotForProfile(peerSnap, "CA");
const oregonHidden = snapshotForProfile(peerSnap, "OR");
assert.equal(JSON.stringify(untouched), JSON.stringify(california));
assert.equal(untouched.metrics.severity.value, 1.8);
assert.equal(untouched.metrics.severity.peer_median, 0.4);
assert.equal(["percent", "ile"].join("") in untouched.metrics.severity, false);
assert.equal("sev_pct" in untouched, false);
assert.equal(oregonHidden.metrics.severity.value, null);
assert.equal(oregonHidden.metrics.severity.peer_median, null);
assert.equal(oregonHidden.metrics.frequency.value, null);
assert.equal(oregonHidden.memory_care_metrics.repeats.peer_median, null);
assert.equal(oregonHidden.trajectory_series, null);
assert.equal(oregonHidden.heatmap, null);
assert.equal(hideOrPeerMetrics(peerSnap, "CA"), peerSnap);
const sample: HomeSampleFacility = {
  id: "home",
  name: "Cedar House",
  city: "Portland",
  state_code: "OR",
  slug: "cedar-house",
  city_slug: "portland",
  beds: 40,
  care_category: "alf_memory_care",
  ...comparisonFieldsFromSnapshot(peerSnap, 40, "OR"),
};
const card = html(createElement(HomeSampleFacilityCard, { facility: sample }));
const mobile = html(createElement(MobileFacilityGradeCard, { facility: sample }));
assert.equal(card.includes(NO_PEER_COMPARISON), true);
assert.equal(mobile.includes(NO_PEER_COMPARISON), true);
assert.equal(card.includes("1.80"), false);
assert.equal(mobile.includes("2.00"), false);
assertNoBanned(card, "sample card");
assertNoBanned(mobile, "mobile card");
const caFields = comparisonFieldsFromSnapshot(peerSnap, 40);
const caFieldsAgain = comparisonFieldsFromSnapshot(peerSnap, 40, "CA");
assert.deepEqual(caFields, caFieldsAgain);
assert.equal(caFields.frequencyValue, 2);

function heroSummary(count: number, withheld: boolean): string {
  return html(
    createElement(InspectionSummary, {
      lastInspected: "Mar 2026",
      inspectionCount: 4,
      citationCount: count,
      citationsWithheld: withheld,
    }),
  );
}
const heroZero = heroSummary(0, true);
const heroSeven = heroSummary(7, true);
const heroCaliforniaZero = heroSummary(0, false);
const heroCaliforniaSeven = heroSummary(7, false);
for (const markup of [heroZero, heroSeven]) {
  assert.equal(/\d+ citations?/.test(markup), false, markup);
  assert.equal(markup.includes("0 citations"), false);
  assert.equal(markup.includes("4 inspections in the last 3 years."), true);
  assert.equal(markup.includes(OR_COUNTS_WITHHELD_SHORT), true);
  assert.equal(markup.includes("Last inspection Mar 2026."), true);
  assertNoBanned(markup, "hero");
}
assert.equal(
  heroCaliforniaZero.includes("Last inspection Mar 2026. 4 inspections and 0 citations in the last 3 years."),
  true,
);
assert.equal(
  heroCaliforniaSeven.includes("Last inspection Mar 2026. 4 inspections and 7 citations in the last 3 years."),
  true,
);
const heroSource = readFileSync(
  new URL("../../components/facility/profile/FacilityHero.tsx", import.meta.url),
  "utf8",
);
assert.ok(heroSource.includes("citationsWithheld={profile.orCitationClaimsWithheld}"));
assert.ok(
  heroSource.indexOf("citationsWithheld={profile.orCitationClaimsWithheld}") >
    heroSource.indexOf("citationCount={profile.totals.deficiencies}"),
);

const pageBlob = [
  profileMarkup,
  oregonList,
  oregonCodeList,
  indexMarkup,
  oregonCompare,
  badge,
  hiddenAnswer.a,
  statText,
  orMeta,
  title,
  titled,
  description ?? "",
  faqText,
  card,
  mobile,
  violationMarkup,
  heroZero,
  heroSeven,
  description ?? "",
  otherDescription,
  recordSentence ?? "",
  proseSnippet,
].join("\n");
assertNoBanned(pageBlob, "T6 oregon fixtures");

// Visit text. A plain Oregon summary stays. A summary, raw note, or plan that
// names a rule code does not, on the inspections page, the profile row, or the email.
const RULE_SUMMARY = "Deficiencies cited: 3 V6702 OAR 333-150-0000";
const PLAIN_SUMMARY = "Staff did not document a resident's fall in the care record.";
const SUMMARY_PAD = " The remainder of the note describes the visit in ordinary words only.";
const ruleSummary = `${RULE_SUMMARY}${SUMMARY_PAD}`;
const plainSummary = `${PLAIN_SUMMARY}${SUMMARY_PAD}`;
const RAW_NOTE =
  "The written file includes OAR 411-050-0750(2)(j) and tag V6702. Additional sentences fill the note so a long raw narrative would have been printed.";
const PLAN = "The home will address tag C0360 before the next survey visit.";

assert.equal(orTextHasRuleCode(RULE_SUMMARY), true);
assert.equal(orTextHasRuleCode("OAR"), true);
assert.equal(orTextHasRuleCode("V6702"), true);
assert.equal(orTextHasRuleCode("C0000"), true);
assert.equal(orTextHasRuleCode("M9999"), true);
assert.equal(orTextHasRuleCode("F0689"), true);
assert.equal(orTextHasRuleCode("A1234"), true);
assert.equal(orTextHasRuleCode("E1234"), true);
assert.equal(orTextHasRuleCode("Z1234"), true);
assert.equal(orTextHasRuleCode("411-050-0750(2)(j)"), true);
assert.equal(orTextHasRuleCode("333-150-0000"), true);
assert.equal(orTextHasRuleCode("309-001-0001"), true);
assert.equal(orTextHasRuleCode(PLAIN_SUMMARY), false);
for (const sample of ["COVID-19", "Room 1204", "A1C", "2024", "V8 juice", "F-tag", ""]) {
  assert.equal(orTextHasRuleCode(sample), false, sample);
}
assert.equal(orTextHasRuleCode(null), false);

function visitTextMarkup(opts: {
  stateCode: string;
  cfg: FacilityProfile["cfg"];
  withheld: boolean;
  summary: string;
  raw: string | null;
  plan: string | null;
}): { page: string; profile: string } {
  const insp = {
    id: "visit-1",
    inspection_date: "2026-06-01",
    inspection_type: "routine",
    is_complaint: false,
    total_deficiency_count: opts.plan ? 1 : 0,
    narrative_summary: opts.summary,
    source_url: null,
    raw_data: opts.raw ? { narrative: opts.raw } : {},
  };
  const defs = opts.plan
    ? [
        {
          id: "d1",
          inspection_id: "visit-1",
          class: null,
          code: "V6702",
          severity: null,
          description: null,
          inspector_narrative: null,
          plan_of_correction: opts.plan,
        },
      ]
    : [];
  const page = html(
    createElement(
      "div",
      null,
      createElement(VisitHeading, {
        insp: insp as InspectionRow,
        findingCount: defs.length,
        stateCode: opts.stateCode,
        cfg: opts.cfg,
      }),
      createElement(InspectionFullText, {
        insp: insp as InspectionRow,
        defs: defs as DeficiencyRow[],
        cfg: opts.cfg,
        hideRuleCodes: opts.withheld,
      }),
    ),
  );
  const profile = html(
    createElement(FacilityFullInspections, {
      profile: {
        orCitationClaimsWithheld: opts.withheld,
        inspections: [insp],
        deficienciesByInspection: new Map([["visit-1", defs]]),
        totals: { inspections: 1, deficiencies: defs.length, typeA: 0, inspectionRows: 1 },
        hiddenOlderCount: 0,
        oldestHiddenYear: null,
        hasRealInspectionText: true,
        olderWindowVisits: 0,
        windowComplaints: 0,
        cfg: opts.cfg,
        facility: {
          id: "home",
          name: "Cedar House",
          state_code: opts.stateCode,
          city_slug: "portland",
          slug: "cedar-house",
        },
        state: { slug: "state" },
      } as unknown as FacilityProfile,
    }),
  );
  return { page, profile };
}

function visitEmail(opts: {
  cfg: FacilityProfile["cfg"];
  summary: string;
  raw: string | null;
  plan: string | null;
}): string {
  return formatInspectionRecord({
    cfg: opts.cfg,
    visits: [
      {
        id: "visit-1",
        inspectionDate: "2026-06-01",
        inspectionType: "routine",
        isComplaint: false,
        narrativeSummary: opts.summary,
        sourceUrl: null,
        raw: opts.raw ? { narrative: opts.raw } : null,
      },
    ],
    findings: opts.plan
      ? [
          {
            id: "d1",
            inspectionId: "visit-1",
            class: null,
            code: "V6702",
            severity: null,
            scopeSeverityCode: null,
            immediateJeopardy: false,
            description: null,
            inspectorNarrative: null,
            stateSeverityRaw: null,
            isRepeat: false,
            planOfCorrection: opts.plan,
            civilMoneyPenalty: null,
            status: null,
          },
        ]
      : [],
    olderVisitCount: 0,
    alerts: false,
    facilityUrl: "https://www.starlynncare.com/oregon/portland/cedar-house",
  }).recentEventsText;
}

function assertNoRuleLeak(text: string, label: string): void {
  assert.equal(text.includes("OAR"), false, label);
  assert.equal(text.includes("V6702"), false, label);
  assert.equal(text.includes("C0360"), false, label);
  assert.equal(text.includes("411-"), false, label);
  assert.equal(text.includes("333-"), false, label);
  assert.equal(text.includes("Read raw inspector notes"), false, label);
}

const coded = visitTextMarkup({
  stateCode: "OR",
  cfg: orProfileConfig,
  withheld: true,
  summary: ruleSummary,
  raw: RAW_NOTE,
  plan: PLAN,
});
const codedEmail = visitEmail({ cfg: orProfileConfig, summary: ruleSummary, raw: RAW_NOTE, plan: PLAN });
for (const [label, text] of [
  ["or page", coded.page],
  ["or profile", coded.profile],
  ["or email", codedEmail],
] as const) {
  assertNoRuleLeak(text, label);
  assert.equal(text.split(OR_REPORT_TEXT_NOT_LOADED).length - 1, 1, label);
}
assert.equal(coded.page.includes("2026"), true);
assert.equal(coded.profile.includes("2026"), true);
assert.equal(codedEmail.includes("2026"), true);

const plain = visitTextMarkup({
  stateCode: "OR",
  cfg: orProfileConfig,
  withheld: true,
  summary: plainSummary,
  raw: null,
  plan: null,
});
const plainEmail = visitEmail({ cfg: orProfileConfig, summary: plainSummary, raw: null, plan: null });
for (const text of [plain.page, plain.profile, plainEmail]) {
  const shown = text.includes(PLAIN_SUMMARY) || text.includes(PLAIN_SUMMARY.replaceAll("'", "&#x27;"));
  assert.equal(shown, true);
  assert.equal(text.includes(OR_REPORT_TEXT_NOT_LOADED), false);
}

for (const [code, cfg] of [
  ["CA", caProfileConfig],
  ["TX", txProfileConfig],
  ["WA", waProfileConfig],
] as const) {
  const shown = visitTextMarkup({
    stateCode: code,
    cfg,
    withheld: false,
    summary: ruleSummary,
    raw: RAW_NOTE,
    plan: PLAN,
  });
  const explicit = visitTextMarkup({
    stateCode: code,
    cfg,
    withheld: false,
    summary: ruleSummary,
    raw: RAW_NOTE,
    plan: PLAN,
  });
  assert.equal(shown.page, explicit.page, code);
  assert.equal(shown.profile, explicit.profile, code);
  assert.equal(shown.page.includes(RULE_SUMMARY), true, code);
  assert.equal(shown.page.includes(RAW_NOTE), true, code);
  assert.equal(shown.page.includes("Read raw inspector notes"), true, code);
  assert.equal(shown.profile.includes(RULE_SUMMARY), true, code);
  const mailed = visitEmail({ cfg, summary: ruleSummary, raw: RAW_NOTE, plan: PLAN });
  assert.equal(mailed.includes(RULE_SUMMARY), true, code);
  assert.equal(mailed.includes("OAR 411-050-0750(2)(j)"), true, code);
  assert.equal(mailed.includes("V6702"), true, code);
}

// T12. This change does not write, and it does not truncate findings.
// Some files this PR must edit already call a read-only RPC (the city page's
// region_hub_stats, the profile loader's wa_latest_posted_report). The check
// is the lines this PR adds, plus every new file, so a pre-existing read is
// not mistaken for a write this change introduced.
const names = execSync("git diff --name-only main; git ls-files --others --exclude-standard", {
  encoding: "utf8",
})
  .split("\n")
  .map((line) => line.trim())
  .filter(Boolean);
for (const name of names) {
  assert.equal(name.startsWith("src/") || name === "package.json", true, name);
  assert.equal(name.startsWith(".github/"), false, name);
  assert.equal(name.startsWith("supabase/"), false, name);
  assert.equal(name.startsWith("scrapers/"), false, name);
  assert.equal(name.startsWith("scripts/"), false, name);
}
const added = execSync("git diff -U0 main -- src", { encoding: "utf8" })
  .split("\n")
  .filter((line) => line.startsWith("+") && !line.startsWith("+++"));
for (const file of [
  "src/lib/facility/orHold.ts",
  "src/lib/facility/orHold.test.ts",
  "src/components/facility/profile/OrViolationsList.tsx",
]) {
  added.push(...readFileSync(file, "utf8").split("\n").map((line) => `+${line}`));
}
for (const line of added) {
  assert.equal(/\.insert\(/.test(line), false, line);
  assert.equal(/\.update\(/.test(line), false, line);
  assert.equal(/\.delete\(/.test(line), false, line);
  assert.equal(/\.upsert\(/.test(line), false, line);
  assert.equal(/\.rpc\(/.test(line), false, line);
}
const listComponent = readFileSync(
  new URL("../../components/facility/profile/OrViolationsList.tsx", import.meta.url),
  "utf8",
);
assert.equal(/slice\(/.test(listComponent), false);

console.log("orHold.test.ts: ok");
