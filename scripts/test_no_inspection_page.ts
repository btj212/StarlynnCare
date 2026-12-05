/**
 * A home with no inspection row says so, and does not get a citation
 * count, a clean-record claim, or a comparison. The sitemap leaves it out.
 *
 * Run: npx tsx scripts/test_no_inspection_page.ts
 */
import assert from "node:assert/strict";
import { renderToStaticMarkup } from "react-dom/server";
import { createElement } from "react";
import { InspectionSummary } from "../src/components/facility/profile/InspectionSummary.tsx";
import {
  NO_INSPECTION_DATA_AVAILABLE,
  citationRecordPhrase,
} from "../src/lib/facility/pageCopy.ts";
import {
  buildFacilityDescription,
  buildFacilityDirectAnswer,
  buildFacilitySnippet,
} from "../src/lib/seo/meta.ts";
import { withoutZeroInspectionHomes } from "../src/lib/sitemap/buildSitemapEntries.ts";
import { readFileSync } from "node:fs";
import { inspectionCountFromQuery, inspectionListFromQuery } from "../src/lib/facility/inspectionPresence.ts";
import { freshenTourQuestions } from "../src/lib/facility/tourQuestions.ts";

const BANNED = /0 citations|no citations|clean record|no violations|compared to|percentile|citations per bed/i;

const html = renderToStaticMarkup(
  createElement(InspectionSummary, {
    lastInspected: null,
    inspectionCount: 0,
    citationCount: 0,
    noInspectionData: true,
  }),
);
assert.match(html, /No inspection data available/);
assert.doesNotMatch(html, BANNED);
assert.doesNotMatch(html, /compared to/i);

const phrase = citationRecordPhrase({
  stateCode: "AZ",
  regulatorAbbr: "ADHS",
  windowCount: 0,
  inspectionCount: 0,
  heldCount: 0,
  inspectionRows: 0,
});
assert.equal(phrase, NO_INSPECTION_DATA_AVAILABLE);
assert.doesNotMatch(phrase, BANNED);

const description = buildFacilityDescription({
  name: "Sakina Assisted Living Care LLC",
  percentile: 90,
  stateName: "Arizona",
  stateCode: "AZ",
  city: "Chandler",
  citationCount: 0,
  inspectionCount: 0,
  agency: "ADHS",
  lastInspected: null,
  inspectionRows: 0,
  peerSentence: "compared to 1,621 Arizona memory-care facilities",
  severityValue: 0.2,
  severityPeerMedian: 0.4,
});
assert.match(description, /No inspection data available/);
assert.doesNotMatch(description, BANNED);

const answer = buildFacilityDirectAnswer({
  name: "Sakina Assisted Living Care LLC",
  city: "Chandler",
  stateName: "Arizona",
  stateCode: "AZ",
  regulatorAbbr: "ADHS",
  licenseNumber: "AL1234",
  inspectionCount: 0,
  citationCount: 0,
  lastInspected: null,
  beds: 10,
  inspectionRows: 0,
});
assert.ok(answer);
assert.match(answer ?? "", /No inspection data available/);
assert.doesNotMatch(answer ?? "", BANNED);

const snippet = buildFacilitySnippet({
  facilityName: "Sakina Assisted Living Care LLC",
  stateName: "Arizona",
  stateCode: "AZ",
  percentile: 90,
  citationCount: 0,
  inspectionCount: 0,
  lastInspectionDate: null,
  inspectionRows: 0,
  peerSentence: "compared to 28 Arizona licensed facilities",
});
assert.match(snippet, /No inspection data available/);
assert.doesNotMatch(snippet, BANNED);

const kept = withoutZeroInspectionHomes(
  [
    { id: "has", slug: "has-one" },
    { id: "none", slug: "none" },
  ],
  new Set(["has"]),
);
assert.deepEqual(kept.map((row) => row.id), ["has", "none"]);

// A window with no visit, and older visits on file, keeps the records sentence.
const older = citationRecordPhrase({
  stateCode: "AZ",
  regulatorAbbr: "ADHS",
  windowCount: 0,
  inspectionCount: 0,
  heldCount: 0,
  earliestInspectionDate: "2020-01-01",
  inspectionRows: 4,
});
assert.match(older, /records we hold/);
assert.doesNotMatch(older, /No inspection data available/);

let errorMarkup = "not rendered";
try {
  inspectionCountFromQuery({ count: null, error: { message: "canceling statement due to statement timeout" } });
  errorMarkup = renderToStaticMarkup(
    createElement(InspectionSummary, {
      lastInspected: null,
      inspectionCount: 0,
      citationCount: 0,
      noInspectionData: true,
    }),
  );
} catch {
  errorMarkup = "error";
}
assert.equal(errorMarkup, "error");
assert.doesNotMatch(errorMarkup, /No inspection data available/);

const waAnswer = buildFacilityDirectAnswer({
  name: "Example Adult Family Home",
  city: "Seattle",
  stateName: "Washington",
  stateCode: "WA",
  regulatorAbbr: "DSHS",
  licenseNumber: "AFH123",
  inspectionCount: 0,
  citationCount: 0,
  lastInspected: null,
  beds: 6,
  inspectionRows: 0,
});
assert.match(waAnswer ?? "", /No inspection data available/);
assert.doesNotMatch(waAnswer ?? "", /no DSHS reports posted/i);
const waSitemap = withoutZeroInspectionHomes(
  [
    { id: "wa-afh", slug: "example-adult-family-home" },
    { id: "wa-visited", slug: "visited-home" },
  ],
  new Set(["wa-visited"]),
);
assert.deepEqual(
  waSitemap.map((row) => row.id),
  ["wa-afh", "wa-visited"],
);

// A real zero may say "0 inspections" or that the window is empty.
// A query error must not. The section is omitted because the read throws.
const ZERO_OR_EMPTY =
  /0 inspections|0 citations|0 complaint|No inspection is in the records we hold|No citations in the|on file yet|no DSHS reports posted|No inspection data available/i;

function renderLoadedSection(input: {
  window: { count: number | null; error: { message: string } | null };
  complaints: { count: number | null; error: { message: string } | null };
  list: { data: { id: string }[] | null; error: { message: string } | null };
}): string {
  const windowCount = inspectionCountFromQuery(input.window);
  const complaintCount = inspectionCountFromQuery(input.complaints);
  const rows = inspectionListFromQuery(input.list);
  const summary = renderToStaticMarkup(
    createElement(InspectionSummary, {
      lastInspected: null,
      inspectionCount: windowCount,
      citationCount: 0,
      complaintCount,
    }),
  );
  const deck = rows.length === 0 ? "No inspection is in the records we hold." : `${rows.length} inspections`;
  const complaints = `${complaintCount} complaint investigations`;
  return `${summary} ${deck} ${complaints}`;
}

const loadedZero = renderLoadedSection({
  window: { count: 0, error: null },
  complaints: { count: 0, error: null },
  list: { data: [], error: null },
});
assert.match(loadedZero, /0 inspections/);
assert.match(loadedZero, /0 citations/);
assert.match(loadedZero, /0 complaint investigations/);
assert.match(loadedZero, /No inspection is in the records we hold/);

const timeout = { message: "canceling statement due to statement timeout" };
const loaded = { count: 2, error: null as { message: string } | null };
const visits = { data: [{ id: "visit-1" }], error: null as { message: string } | null };
const errored = [
  {
    name: "window count",
    window: { count: null, error: timeout },
    complaints: loaded,
    list: visits,
  },
  {
    name: "complaint count",
    window: loaded,
    complaints: { count: null, error: timeout },
    list: visits,
  },
  {
    name: "short inspection list",
    window: loaded,
    complaints: loaded,
    list: { data: null, error: timeout },
  },
];
for (const item of errored) {
  let markup = "rendered";
  try {
    markup = renderLoadedSection(item);
  } catch (err) {
    markup = "omitted";
    assert.match(err instanceof Error ? err.message : "", /statement timeout/, item.name);
  }
  assert.equal(markup, "omitted", item.name);
  assert.doesNotMatch(markup, ZERO_OR_EMPTY, item.name);
}

const loader = readFileSync("src/lib/facility/loadFacilityProfile.ts", "utf8");
const head = loader.slice(loader.indexOf("async function inspectionHead"), loader.indexOf("const [allTimeInspections"));
assert.equal(head.includes("return 0"), false);
assert.equal(head.includes("inspectionCountFromQuery"), true);
assert.equal(loader.includes("inspectionListFromQuery"), true);
assert.equal(loader.includes('console.error("[loadFacilityProfile] light inspection list:"'), false);
assert.equal(loader.includes('console.error("[loadFacilityProfile] inspection count:"'), false);

const NEUTRAL_TOUR =
  "Has the state inspected this home yet, and can you share any report you receive?";
const emptyLive = {
  lastVisitLabel: null,
  lastVisitIsComplaint: false,
  complaintsInWindow: 0,
  windowCitations: 0,
  basisRecorded: false,
};
for (const [stateCode, agencyShort] of [
  ["AZ", "ADHS"],
  ["WA", "DSHS"],
  ["CA", "CDSS"],
] as const) {
  const questions = freshenTourQuestions([], {
    ...emptyLive,
    stateCode,
    agencyShort,
    inspectionRows: 0,
  });
  assert.equal(questions[2], NEUTRAL_TOUR, stateCode);
  assert.equal(questions.some((question) => question.includes(agencyShort)), false, stateCode);
  assert.doesNotMatch(questions.join(" "), /best|top-rated|does not offer memory care|0 citations|clean record/i);
}
const inspectedTour = freshenTourQuestions([], {
  ...emptyLive,
  stateCode: "AZ",
  agencyShort: "ADHS",
  inspectionRows: 2,
});
assert.equal(
  inspectedTour[2],
  "Can you walk through the latest ADHS report with a family before a move-in?",
);
assert.equal(inspectedTour.includes(NEUTRAL_TOUR), false);
const omittedCount = freshenTourQuestions([], {
  ...emptyLive,
  stateCode: "WA",
  agencyShort: "DSHS",
});
assert.equal(
  omittedCount[2],
  "Can you walk through the latest DSHS report with a family before a move-in?",
);
const tourCall = loader.slice(loader.indexOf("freshenTourQuestions(storedTourQuestions"));
assert.equal(tourCall.includes("inspectionRows: bundle.allTimeInspections"), true);

console.log("test_no_inspection_page: ok");
