/**
 * Why these checks exist:
 * A home with no inspection rows was summarized as "0 inspections and 0
 * citations in the last 3 years," which reads as a clean inspected home.
 * Amani Peace AFH (WA 0000758437) and Sakina Assisted Living Care (AZ
 * ALH20408) have no inspection rows. The Rosemount (MN ALRC:845) has one
 * visit, on 2023-07-12, outside the 3-year window, with citations on that
 * visit. Texas keeps its unpublished-results sentence. Utah secure_beds
 * comes from the UGRC facility layer; a count above zero is the basis,
 * and null or zero stays unrecorded.
 *
 * Run: npx tsx scripts/test_no_records_hero_copy.ts
 */
import assert from "node:assert/strict";
import { createElement, type ReactElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { InspectionSummary } from "../src/components/facility/profile/InspectionSummary.tsx";
import {
  MEMORY_CARE_BASIS_UNRECORDED,
  memoryCareBasis,
} from "../src/lib/facility/memoryCareBasis.ts";
import {
  citationRecordPhrase,
  emptyWindowSummary,
  facilityPageNoun,
  inspectionRecordsHeld,
  NO_INSPECTION_RECORDS_HELD,
  OLDER_INSPECTIONS_HELD,
  utahStoredLicenseNoun,
} from "../src/lib/facility/pageCopy.ts";
import { TEXAS_RECENT_RESULTS } from "../src/lib/facility/texasRecord.ts";
import {
  buildFacilityDescription,
  buildFacilityDirectAnswer,
  buildFacilityTitle,
} from "../src/lib/seo/meta.ts";

const TODAY = "2026-12-03";

function visible(node: ReactElement): string {
  return renderToStaticMarkup(node)
    .replace(/<[^>]+>/g, "")
    .replace(/&#x27;/g, "'")
    .replace(/&#39;/g, "'")
    .replace(/&amp;/g, "&");
}

assert.equal(
  inspectionRecordsHeld({
    windowInspectionCount: 0,
    windowComplaintCount: 0,
    hiddenOlderCount: 0,
    lightDates: [],
    today: TODAY,
  }),
  "none",
  "no rows: the light list and the older count are both empty",
);
assert.equal(
  inspectionRecordsHeld({
    windowInspectionCount: 0,
    windowComplaintCount: 0,
    hiddenOlderCount: 1,
    lightDates: ["2023-07-12"],
    today: TODAY,
  }),
  "older",
  "older-only: the visit we hold is outside the window",
);
assert.equal(
  inspectionRecordsHeld({
    windowInspectionCount: 0,
    windowComplaintCount: 0,
    hiddenOlderCount: 0,
    lightDates: ["2023-07-12"],
    today: TODAY,
  }),
  "older",
  "the light list still counts when the older head count is missing",
);
assert.equal(
  inspectionRecordsHeld({
    windowInspectionCount: 2,
    windowComplaintCount: 0,
    hiddenOlderCount: 3,
    lightDates: ["2026-06-01", "2022-01-01"],
    today: TODAY,
  }),
  "window",
);
assert.equal(
  inspectionRecordsHeld({
    windowInspectionCount: 0,
    windowComplaintCount: 1,
    hiddenOlderCount: 0,
    lightDates: ["2026-06-01"],
    today: TODAY,
  }),
  "window",
  "a Washington complaint in the window is a row, not an empty file",
);

const noneHero = visible(
  createElement(InspectionSummary, {
    lastInspected: null,
    inspectionCount: 0,
    citationCount: 0,
    recordsHeld: "none",
  }),
);
assert.equal(noneHero, NO_INSPECTION_RECORDS_HELD);
assert.equal(noneHero, "We don't hold any inspection records for this home.");
assert.doesNotMatch(noneHero, /0 inspections/);
assert.doesNotMatch(noneHero, /0 citations/);
assert.doesNotMatch(noneHero, /\byet\b/);

const azAnswer = buildFacilityDirectAnswer({
  name: "SAKINA ASSISTED LIVING CARE LLC",
  city: "Chandler",
  stateName: "Arizona",
  stateCode: "AZ",
  regulatorAbbr: "ADHS",
  licenseNumber: "ALH20408",
  inspectionCount: 0,
  citationCount: 0,
  lastInspected: null,
  beds: 5,
  azLicenseLevel: "Directed Care",
  basisRecorded: true,
  facilityNoun: "Directed Care licensed home",
  recordsHeld: "none",
});
assert.ok(azAnswer);
const azHero = `${noneHero}\n${azAnswer}`;
assert.match(azHero, /We don't hold any inspection records for this home\./);
assert.match(
  azAnswer,
  /Its state license details are on this page; StarlynnCare does not take referral fees\.$/,
);
assert.doesNotMatch(azAnswer, /inspection record is on this page/);
assert.doesNotMatch(azAnswer, /Read the dated inspection record/);
assert.doesNotMatch(azHero, /inspection record is on this page/);
assert.doesNotMatch(azHero, /Read the dated inspection record/);
assert.doesNotMatch(azHero, /0 inspections/);
assert.doesNotMatch(azHero, /0 citations/);
assert.doesNotMatch(azHero, /\byet\b/);

const azTitle = buildFacilityTitle({
  name: "SAKINA ASSISTED LIVING CARE LLC",
  stateName: "Arizona",
  stateCode: "AZ",
  percentile: null,
  city: "Chandler",
  citationCount: 0,
  inspectionCount: 0,
  azLicenseLevel: "Directed Care",
});
assert.equal(azTitle, "SAKINA ASSISTED LIVING CARE LLC, Chandler: Directed Care Home");
assert.doesNotMatch(azTitle, /0 inspections|0 citations/);
const azDesc = buildFacilityDescription({
  name: "SAKINA ASSISTED LIVING CARE LLC",
  percentile: null,
  stateName: "Arizona",
  stateCode: "AZ",
  city: "Chandler",
  citationCount: 0,
  inspectionCount: 0,
  agency: "ADHS",
  lastInspected: null,
  recordsHeld: "none",
  basisRecorded: true,
  severityValue: 0,
  severityPeerMedian: 0.9,
  windowMonths: 36,
});
assert.match(azDesc, /No ADHS inspection is in the records we hold/);
assert.match(azDesc, /See its state license details on StarlynnCare\./);
assert.doesNotMatch(azDesc, /inspection record on StarlynnCare/);
assert.doesNotMatch(azDesc, /0 inspections and 0 citations/);
assert.doesNotMatch(azDesc, /Weighted citations per bed/);

const waTitle = buildFacilityTitle({
  name: "Amani Peace AFH LLC",
  stateName: "Washington",
  stateCode: "WA",
  waFacilityType: "AFH",
  dementiaTier: "credential",
  percentile: null,
  city: "Puyallup",
  citationCount: 0,
  inspectionCount: 0,
});
assert.equal(waTitle, "Amani Peace AFH LLC, Puyallup: Adult Family Home, Dementia Credential");
assert.doesNotMatch(waTitle, /0 inspections|0 citations/);

const olderHero = visible(
  createElement(InspectionSummary, {
    lastInspected: "July 12, 2023",
    inspectionCount: 0,
    citationCount: 0,
    recordsHeld: "older",
  }),
);
assert.equal(
  olderHero,
  "Last inspection July 12, 2023. No inspections in the last 3 years. The visits we hold are older.",
);
assert.equal(
  olderHero,
  `Last inspection July 12, 2023. ${OLDER_INSPECTIONS_HELD}`,
);
assert.doesNotMatch(olderHero, /clean/i);
assert.doesNotMatch(olderHero, /0 inspections and 0 citations/);

const rosemountCite = citationRecordPhrase({
  stateCode: "MN",
  regulatorAbbr: "MDH",
  windowCount: 0,
  inspectionCount: 0,
  heldCount: 9,
  olderCitation: true,
  lastCitationDate: "2023-07-12",
});
assert.equal(
  rosemountCite,
  "No inspections in the last 3 years. Last citation Jul 12, 2023",
);
assert.doesNotMatch(rosemountCite, /0 citations/);
assert.doesNotMatch(rosemountCite, /clean/i);

const olderVerdict = `A 115-bed ALF · Memory Care. ${emptyWindowSummary("July 12, 2023")}`;
assert.equal(
  olderVerdict,
  "A 115-bed ALF · Memory Care. No inspections in the last 3 years. Last inspected July 12, 2023.",
);
assert.doesNotMatch(olderVerdict, /0 citations/);
assert.doesNotMatch(olderVerdict, /Weighted citations per bed/);
assert.doesNotMatch(olderVerdict, /Last citation/);

const olderDesc = buildFacilityDescription({
  name: "The Rosemount",
  percentile: null,
  stateName: "Minnesota",
  stateCode: "MN",
  city: "Rosemount",
  citationCount: 0,
  inspectionCount: 0,
  agency: "MDH",
  lastInspected: "July 12, 2023",
  heldCount: 9,
  olderCitation: true,
  lastCitationDate: "2023-07-12",
  recordsHeld: "older",
  basisRecorded: true,
  severityValue: 0,
  severityPeerMedian: 0.19,
  windowMonths: 36,
});
assert.match(olderDesc, /No inspections in the last 3 years\. Last inspected July 12, 2023/);
assert.match(olderDesc, /Read the full MDH inspection record on StarlynnCare\./);
assert.doesNotMatch(olderDesc, /0 citations/);
assert.doesNotMatch(olderDesc, /Weighted citations per bed/);
assert.doesNotMatch(olderDesc, /Last citation/);
assert.doesNotMatch(olderDesc, /no MDH inspection is in the records we hold/);
assert.doesNotMatch(olderDesc, /clean/i);

const citationBacked = citationRecordPhrase({
  stateCode: "MN",
  regulatorAbbr: "MDH",
  windowCount: 0,
  inspectionCount: 4,
  heldCount: 9,
  olderCitation: true,
  lastCitationDate: "2023-07-12",
});
assert.match(citationBacked, /Last citation Jul 12, 2023/);
const dateWithoutRow = citationRecordPhrase({
  stateCode: "MN",
  regulatorAbbr: "MDH",
  windowCount: 0,
  inspectionCount: 0,
  heldCount: 1,
  olderCitation: false,
  lastCitationDate: "2023-07-12",
});
assert.doesNotMatch(dateWithoutRow, /Last citation/);
assert.match(dateWithoutRow, /No inspections in the last 3 years/);

const windowHero = visible(
  createElement(InspectionSummary, {
    lastInspected: "July 1, 2026",
    inspectionCount: 2,
    citationCount: 1,
    recordsHeld: "window",
  }),
);
assert.equal(windowHero, "Last inspection July 1, 2026. 2 inspections and 1 citation in the last 3 years.");
const windowDesc = buildFacilityDescription({
  name: "The Peaks at Clinton",
  percentile: null,
  stateName: "Utah",
  stateCode: "UT",
  city: "Clinton",
  citationCount: 26,
  inspectionCount: 12,
  agency: "DLBC",
  lastInspected: "May 11, 2026",
  recordsHeld: "window",
  licenseType: "Assisted Living Facility - Type II",
});
assert.match(windowDesc, /Read the full DLBC inspection record on StarlynnCare\./);
assert.doesNotMatch(windowDesc, /See its state license details on StarlynnCare/);

const txHero = visible(
  createElement(InspectionSummary, {
    lastInspected: "February 16, 2023",
    inspectionCount: 0,
    citationCount: 0,
    texasRecordUrl: "https://apps.hhs.texas.gov/LTCSearch/",
  }),
);
assert.equal(
  txHero,
  `Last inspection February 16, 2023. ${TEXAS_RECENT_RESULTS} Texas HHS record`,
);
assert.doesNotMatch(txHero, /We don't hold/);
assert.doesNotMatch(txHero, /visits we hold are older/);
assert.doesNotMatch(txHero, /0 citations/);

const txEvenIfFlagged = visible(
  createElement(InspectionSummary, {
    lastInspected: "February 16, 2023",
    inspectionCount: 0,
    citationCount: 0,
    texasRecordUrl: "https://apps.hhs.texas.gov/LTCSearch/",
    recordsHeld: "none",
  }),
);
assert.equal(txEvenIfFlagged, txHero);

const peaks = memoryCareBasis({ state_code: "UT", secure_beds: 66 });
assert.equal(peaks.recorded, true);
assert.equal(peaks.kind, "memory-care");
assert.equal(
  peaks.label,
  "The Utah state facility record lists 66 secure beds at this facility.",
);
assert.doesNotMatch(peaks.label, /not yet recorded/);

const riverton = memoryCareBasis({ state_code: "UT", secure_beds: 53 });
assert.equal(
  riverton.label,
  "The Utah state facility record lists 53 secure beds at this facility.",
);
assert.doesNotMatch(riverton.label, /not yet recorded/);

const utahBlank = memoryCareBasis({ state_code: "UT", secure_beds: null });
assert.equal(utahBlank.recorded, false);
assert.equal(utahBlank.label, MEMORY_CARE_BASIS_UNRECORDED);

const utahZero = memoryCareBasis({ state_code: "UT", secure_beds: 0 });
assert.equal(utahZero.recorded, false);
assert.equal(utahZero.label, MEMORY_CARE_BASIS_UNRECORDED);

const pennsylvania = memoryCareBasis({ state_code: "PA", secure_beds: 12 });
assert.equal(pennsylvania.label, MEMORY_CARE_BASIS_UNRECORDED);
assert.doesNotMatch(pennsylvania.label, /secure beds/);

function utahAnswer(name: string, city: string, license: string, beds: number, licenseType: string) {
  return buildFacilityDirectAnswer({
    name,
    city,
    stateName: "Utah",
    stateCode: "UT",
    regulatorAbbr: "DLBC",
    licenseNumber: license,
    inspectionCount: 12,
    citationCount: 26,
    lastInspected: "May 11, 2026",
    beds,
    basisRecorded: true,
    licenseType,
  });
}
const peaksAnswer = utahAnswer(
  "The Peaks at Clinton",
  "Clinton",
  "F23-106605",
  66,
  "Assisted Living Facility - Type II",
);
const lodgeAnswer = utahAnswer(
  "The Lodge at Riverton",
  "Riverton",
  "F23-106552",
  53,
  "Assisted Living Facility - Type II",
);
for (const answer of [peaksAnswer, lodgeAnswer]) {
  assert.match(answer ?? "", /licensed assisted living home/);
  assert.doesNotMatch(answer ?? "", /licensed memory care/i);
  assert.doesNotMatch(answer ?? "", /memory care/i);
  assert.match(
    answer ?? "",
    /Read the dated inspection record on this page; StarlynnCare does not take referral fees\.|The inspection record is on this page\./,
  );
  assert.doesNotMatch(answer ?? "", /state license details are on this page/);
}
const longNoRow = buildFacilityDirectAnswer({
  name: "A Very Long Licensed Home Name That Pushes The Direct Answer Past Sixty Words",
  city: "Chandler",
  stateName: "Arizona",
  stateCode: "AZ",
  regulatorAbbr: "ADHS",
  licenseNumber: "ALH20408",
  inspectionCount: 0,
  citationCount: 0,
  lastInspected: null,
  beds: 5,
  basisRecorded: true,
  facilityNoun: "Directed Care licensed home",
  recordsHeld: "none",
});
assert.match(
  longNoRow ?? "",
  /Its state license details are on this page; StarlynnCare does not take referral fees\.$/,
);
assert.doesNotMatch(longNoRow ?? "", /inspection record is on this page/);
assert.doesNotMatch(longNoRow ?? "", /Read the dated inspection record/);
assert.equal(utahStoredLicenseNoun("Nursing Care Facility"), "licensed nursing care facility");
assert.equal(utahStoredLicenseNoun("Hospital"), "licensed hospital");
assert.equal(utahStoredLicenseNoun(null), "licensed home");
assert.equal(
  facilityPageNoun({ stateCode: "MN", basisRecorded: true }),
  "licensed memory care home",
);
assert.equal(
  facilityPageNoun({ stateCode: "OR", basisRecorded: true }),
  "licensed memory care home",
);
assert.equal(
  facilityPageNoun({ stateCode: "TX", basisRecorded: true }),
  "licensed memory care home",
);
assert.equal(
  facilityPageNoun({ stateCode: "AZ", basisRecorded: true }),
  "Directed Care licensed home",
);
assert.equal(
  facilityPageNoun({ stateCode: "WA", basisRecorded: true }),
  "licensed home that may serve residents with dementia",
);
assert.doesNotMatch(
  facilityPageNoun({ stateCode: "CA", basisRecorded: true }),
  /licensed memory care/i,
);
assert.doesNotMatch(
  facilityPageNoun({ stateCode: "IL", basisRecorded: true }),
  /licensed memory care/i,
);
assert.doesNotMatch(
  facilityPageNoun({ stateCode: "MO", basisRecorded: true }),
  /licensed memory care/i,
);

const fresh = [NO_INSPECTION_RECORDS_HELD, OLDER_INSPECTIONS_HELD, peaks.label, riverton.label];
for (const line of fresh) {
  assert.doesNotMatch(line, /\bbest\b/i);
  assert.doesNotMatch(line, /top-rated/i);
  assert.doesNotMatch(line, /does not offer memory care/i);
  assert.doesNotMatch(line, /clean record/i);
  assert.doesNotMatch(line, /0 citations/);
}

console.log("no-records hero copy: ok");
