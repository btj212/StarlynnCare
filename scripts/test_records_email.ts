/**
 * Why these checks exist:
 * The records email used to list three dates and a per-bed comparison, and
 * it said the citations had been translated. Families were promised the
 * state file. The email quotes that file, labels a rule-only row as the
 * rule, uses each state's own tag, and stops before Gmail clips the message.
 * The comparison stays on the profile page.
 *
 * Run: npm run test:records-email
 */
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readdirSync, readFileSync } from "node:fs";
import {
  EMAIL_PEER_COMPARISON_LINE,
  RECORDS_SINCE,
  formatInspectionRecord,
  type RecordFinding,
  type RecordVisit,
} from "../src/lib/email/formatInspectionRecord";
import { getStateProfileConfig } from "../src/lib/states/profileConfig";

const PROFILE = "https://www.starlynncare.com/california/anaheim/britta-care-5809";

function visit(overrides: Partial<RecordVisit> & Pick<RecordVisit, "id" | "inspectionDate">): RecordVisit {
  return {
    inspectionType: "inspection",
    isComplaint: false,
    narrativeSummary: null,
    sourceUrl: null,
    raw: null,
    ...overrides,
  };
}

function finding(
  overrides: Partial<RecordFinding> & Pick<RecordFinding, "id" | "inspectionId">,
): RecordFinding {
  return {
    class: null,
    code: null,
    severity: null,
    scopeSeverityCode: null,
    immediateJeopardy: false,
    description: null,
    inspectorNarrative: null,
    stateSeverityRaw: null,
    isRepeat: false,
    planOfCorrection: null,
    civilMoneyPenalty: null,
    status: null,
    ...overrides,
  };
}

assert.equal(RECORDS_SINCE, "2021-01-01");
assert.equal(EMAIL_PEER_COMPARISON_LINE, "");

const ca = formatInspectionRecord({
  cfg: getStateProfileConfig("CA"),
  facilityUrl: PROFILE,
  olderVisitCount: 1,
  alerts: true,
  visits: [
    visit({
      id: "v-new",
      inspectionDate: "2026-09-23",
      inspectionType: "other",
      sourceUrl: "https://www.ccld.dss.ca.gov/transparencyapi/api/FacilityReports?facNum=306005809&inx=8",
    }),
    visit({
      id: "v-cited",
      inspectionDate: "2026-08-12",
      inspectionType: "other",
      sourceUrl: "https://example.test/report",
    }),
  ],
  findings: [
    finding({
      id: "f-header",
      inspectionId: "v-cited",
      code: "F0000",
      inspectorNarrative: "This survey header must not be emailed as a citation.",
    }),
    finding({
      id: "f-a",
      inspectionId: "v-cited",
      class: "Type A",
      code: "87204(b)",
      isRepeat: true,
      inspectorNarrative: "A resident who was not ambulatory was in bedroom 1. trarining typo stays.",
      planOfCorrection: "The home said it would move the resident. This plan heading must not be added for California.",
    }),
  ],
});

assert.match(ca.recordSummary, /2 visits since January 1, 2021/);
assert.match(ca.recordSummary, /1 of them has citations \(1 in all\)/);
assert.match(ca.recordSummary, /None of these visits is marked as a complaint investigation/);
assert.match(ca.recordSummary, /1 visit from before 2021 is on the profile/);
assert.match(ca.recentEventsText, /September 23, 2026 — Other Visit/);
assert.match(ca.recentEventsText, /No citations in the records we hold/);
// California renumbers its report list, so a stored list position can open the wrong report.
assert.match(ca.recentEventsText, /carefacilitysearch\/FacDetail\/306005809/);
assert.equal(ca.recentEventsText.includes("inx="), false);
assert.match(ca.recentEventsText, /August 12, 2026 — Other Visit/);
assert.match(ca.recentEventsText, /Type A · 22 CCR §87204\(b\) · Repeat/);
assert.match(ca.recentEventsText, /Verbatim citation text/);
assert.match(ca.recentEventsText, /trarining typo stays/);
assert.equal(ca.recentEventsText.includes("survey header"), false);
assert.equal(ca.recentEventsText.includes("The home's plan of correction"), false);
assert.match(ca.recentEventsText, /signed up to hear when the state posts a new inspection/);
// The email holds our summaries too, so it may not say everything is copied.
assert.match(ca.recentEventsText, /Text marked verbatim is copied from the state file/);
assert.match(ca.recentEventsText, /written by StarlynnCare/);
assert.equal(ca.recentEventsText.includes("They are not a translation"), false);
assert.equal(ca.recentEventsText.includes("peer median"), false);
assert.equal(ca.recentEventsText.includes("Weighted citations"), false);
assert.equal(ca.recentEventsText.includes("translated"), false);
assert.equal(ca.truncated, false);

const quiet = formatInspectionRecord({
  cfg: getStateProfileConfig("CA"),
  facilityUrl: PROFILE,
  olderVisitCount: 0,
  alerts: false,
  visits: [],
  findings: [],
});
assert.match(quiet.recordSummary, /No inspections since January 1, 2021/);
assert.equal(quiet.recentEventsText.includes("signed up"), false);

const missouri = formatInspectionRecord({
  cfg: getStateProfileConfig("MO"),
  facilityUrl: PROFILE,
  olderVisitCount: 0,
  alerts: false,
  visits: [visit({ id: "mo", inspectionDate: "2024-03-01", inspectionType: "inspection" })],
  findings: [
    finding({
      id: "mo-f",
      inspectionId: "mo",
      class: "Class II",
      code: "86.047",
      description: "The cited rule text is long enough to stand as the regulation, not a scene from the building.",
    }),
  ],
});
assert.match(missouri.recentEventsText, /Class II/);
assert.match(missouri.recentEventsText, /Regulation cited · 19 CSR §86\.047/);
assert.match(missouri.recentEventsText, /not the inspector's specific finding/);
assert.equal(missouri.recentEventsText.includes("Verbatim citation text"), false);

// Washington DSHS rows hold a model summary of the PDF, not the state's words
// (wa_pdf_parse.py asks for a plain-language description). Never "verbatim".
const washington = formatInspectionRecord({
  cfg: getStateProfileConfig("WA"),
  facilityUrl: PROFILE,
  olderVisitCount: 0,
  alerts: false,
  visits: [visit({ id: "wa", inspectionDate: "2025-04-01", inspectionType: "standard" })],
  findings: [
    finding({
      id: "wa-f",
      inspectionId: "wa",
      code: "WAC 388-78A-2305",
      description: "The facility failed to serve hot food at required holding temperatures during lunch service.",
    }),
    finding({
      id: "wa-g",
      inspectionId: "wa",
      code: "F0689",
      description: "Ensure that a nursing home area is free from accident hazards and provides adequate supervision.",
    }),
  ],
});
assert.equal(washington.recentEventsText.includes("Verbatim citation text"), false);
assert.match(washington.recentEventsText, /Summary of the citation, from the state report/);
assert.match(washington.recentEventsText, /StarlynnCare wrote this summary from the state's PDF report/);
assert.equal(washington.recentEventsText.includes('"The facility failed to serve hot food'), false);
// A CMS F-tag title is the rule, in every state.
assert.match(washington.recentEventsText, /Regulation cited · [^\n]*F0689/);

const pdfOnly = formatInspectionRecord({
  cfg: getStateProfileConfig("WA"),
  facilityUrl: PROFILE,
  olderVisitCount: 0,
  alerts: false,
  visits: [visit({ id: "wa", inspectionDate: "2023-01-15", inspectionType: "inspection" })],
  findings: [
    finding({
      id: "wa-f",
      inspectionId: "wa",
      stateSeverityRaw: "Type B",
      description: "WA DSHS report: https://example.test/file.pdf",
    }),
  ],
});
// Our PDF reader chose "Type B". Washington does not use it, so it is not printed.
assert.doesNotMatch(pdfOnly.recentEventsText, /Type B/);
assert.match(pdfOnly.recentEventsText, /only as a link to the state's PDF/);
// A PDF link is not a citation, so the summary must not count it as one.
assert.match(pdfOnly.recordSummary, /For 1 visit we hold only a link to the state's PDF/);
assert.doesNotMatch(pdfOnly.recordSummary, /has citations/);

const stopped = formatInspectionRecord({
  cfg: getStateProfileConfig("CA"),
  facilityUrl: PROFILE,
  olderVisitCount: 0,
  alerts: false,
  visits: [
    visit({
      id: "v-stopped",
      inspectionDate: "2026-11-23",
      raw: { narrative: "LPA toured the home. LPA unable to complete Annual Inspection." },
    }),
  ],
  findings: [],
});
assert.match(stopped.recentEventsText, /This inspection was not finished\. The inspector wrote: "LPA unable to complete Annual Inspection\."/);
assert.match(stopped.recentEventsText, /for the part that was inspected/);
assert.equal(pdfOnly.recentEventsText.includes("example.test/file.pdf"), false);

const complaint = formatInspectionRecord({
  cfg: getStateProfileConfig("AZ"),
  facilityUrl: PROFILE,
  olderVisitCount: 0,
  alerts: false,
  visits: [
    visit({
      id: "az",
      inspectionDate: "2025-05-02",
      inspectionType: "Complaint;Compliance (Annual)",
      isComplaint: true,
      raw: { inspection_type_raw: "Complaint;Compliance (Annual)", outcome: "Substantiated" },
      narrativeSummary: "x".repeat(40),
    }),
  ],
  findings: [],
});
assert.match(complaint.recentEventsText, /Complaint and Compliance \(Annual\)/);
assert.match(complaint.recentEventsText, /Outcome on file: Substantiated/);
assert.match(complaint.recentEventsText, /Full citation details are on file with the state/);
assert.equal(complaint.recentEventsText.includes("Plain-language summary"), false);
assert.match(complaint.recordSummary, /1 of these visits is marked as a complaint investigation/);

const summarized = formatInspectionRecord({
  cfg: getStateProfileConfig("AZ"),
  facilityUrl: PROFILE,
  olderVisitCount: 0,
  alerts: false,
  visits: [
    visit({
      id: "az2",
      inspectionDate: "2025-06-01",
      inspectionType: "inspection",
      narrativeSummary: "A stored summary that is long enough to show, and that the email must not rename as a translation we wrote for the family.",
    }),
  ],
  findings: [],
});
assert.match(summarized.recentEventsText, /Plain-language summary:/);
assert.match(summarized.recentEventsText, /must not rename as a translation/);

const pennsylvania = formatInspectionRecord({
  cfg: getStateProfileConfig("PA"),
  facilityUrl: PROFILE,
  olderVisitCount: 0,
  alerts: false,
  visits: [visit({ id: "pa", inspectionDate: "2024-11-01" })],
  findings: [
    finding({
      id: "pa-f",
      inspectionId: "pa",
      code: "55 Pa Code § 2600.171",
      status: "corrected",
      civilMoneyPenalty: "250",
      planOfCorrection: "The home wrote a plan that is long enough to include in the email.",
    }),
  ],
});
assert.match(pennsylvania.recentEventsText, /Marked corrected on the DHS report/);
assert.match(pennsylvania.recentEventsText, /Fine: \$250/);
assert.match(pennsylvania.recentEventsText, /The home's plan of correction:/);

const illinois = formatInspectionRecord({
  cfg: getStateProfileConfig("IL"),
  facilityUrl: PROFILE,
  olderVisitCount: 0,
  alerts: false,
  visits: [visit({ id: "il", inspectionDate: "2024-11-02" })],
  findings: [
    finding({
      id: "il-f",
      inspectionId: "il",
      severity: 3,
      code: "295.6010",
      status: "open",
      civilMoneyPenalty: 500,
      description: "Illinois stores the cited rule here, and the open status is a backfill default that the email must not show.",
    }),
  ],
});
assert.match(illinois.recentEventsText, /Type 1/);
assert.match(illinois.recentEventsText, /Regulation cited/);
assert.match(illinois.recentEventsText, /Fine: \$500/);
assert.equal(illinois.recentEventsText.includes("Not marked corrected"), false);

const adultFamily = formatInspectionRecord({
  cfg: getStateProfileConfig("WA"),
  facilityUrl: PROFILE,
  olderVisitCount: 0,
  alerts: false,
  visits: [visit({ id: "afh", inspectionDate: "2024-01-01" })],
  findings: [
    finding({
      id: "afh-f",
      inspectionId: "afh",
      code: "388-78A-2120",
      stateSeverityRaw: "Type C",
      inspectorNarrative: "The caregiver did not have a current first aid card on file.",
    }),
  ],
});
const nursing = formatInspectionRecord({
  cfg: getStateProfileConfig("WA", "NH"),
  facilityUrl: PROFILE,
  olderVisitCount: 0,
  alerts: false,
  visits: [visit({ id: "nh", inspectionDate: "2024-01-01" })],
  findings: [
    finding({
      id: "nh-f",
      inspectionId: "nh",
      code: "F689",
      scopeSeverityCode: "G",
      stateSeverityRaw: "G",
      inspectorNarrative: "A nursing home uses the CMS harm label for the same letter.",
    }),
  ],
});
assert.match(adultFamily.recentEventsText, /WAC §388-78A-2120/);
assert.doesNotMatch(adultFamily.recentEventsText, /Type C/);
assert.match(nursing.recentEventsText, /Harm \(G\)/);
assert.equal(adultFamily.recentEventsText.includes("Harm (G)"), false);

const huge = "N".repeat(2000);
const capped = formatInspectionRecord({
  cfg: getStateProfileConfig("CA"),
  facilityUrl: PROFILE,
  olderVisitCount: 0,
  alerts: true,
  charCap: 800,
  visits: [visit({ id: "big", inspectionDate: "2026-08-12", inspectionType: "other" })],
  findings: [
    finding({
      id: "big-f",
      inspectionId: "big",
      class: "Type A",
      code: "87309(a)",
      inspectorNarrative: huge,
    }),
  ],
});
assert.equal(capped.truncated, true);
assert.equal(capped.recentEventsText.includes(huge), false);
assert.match(capped.recentEventsText, /This email stops here so the message can be delivered/);
assert.match(capped.recentEventsText, new RegExp(PROFILE.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")));
assert.match(capped.recentEventsText, /signed up to hear/);
assert.ok(capped.recentEventsText.length <= 800);

const recordsTemplate = readFileSync("src/lib/email/templates/records-email.mjml", "utf8");
const welcomeTemplate = readFileSync("src/lib/email/templates/watch-welcome.mjml", "utf8");
const welcomeDigest = readFileSync("src/lib/watch/buildWatchWelcomeDigest.ts", "utf8");
const offer = readFileSync("src/lib/facility/offers.ts", "utf8");
assert.equal(recordsTemplate.includes("How it compares"), false);
assert.equal(recordsTemplate.includes("translated"), false);
assert.equal(recordsTemplate.includes("Full Inspection Record"), false);
assert.match(recordsTemplate, /What the state wrote/);
assert.match(recordsTemplate, /Visits and citations/);
assert.match(recordsTemplate, /recentEventsText/);
assert.equal(welcomeTemplate.includes("How it compares"), false);
assert.equal(welcomeTemplate.includes("severityRankLine"), false);
assert.equal(welcomeDigest.includes("facility_snapshot"), false);
assert.equal(welcomeDigest.includes("weightedCitationsPerBedPhrase"), false);
assert.equal(offer.includes("translated and emailed"), false);

// Every sent template carries the same footer line. A family who only
// opens the email still sees that the report was assembled automatically
// and that the state record is the source to check.
const disclaimer =
  "These reports are compiled and summarized automatically. They can contain errors, and we can make mistakes. Please read the full state record.";
for (const file of readdirSync("src/lib/email/templates")) {
  if (!file.endsWith(".mjml")) continue;
  const body = readFileSync(`src/lib/email/templates/${file}`, "utf8");
  assert.ok(body.includes(disclaimer), `${file} is missing the report disclaimer`);
}

// The Loops upload is the zip, not the mjml. A drift is how the commission
// sentence stayed in the records package after the mjml had already dropped it.
const zipDiffs = execFileSync(
  "python3",
  [
    "-c",
    [
      "import pathlib, sys, zipfile",
      "root = pathlib.Path('src/lib/email/templates')",
      "bad = []",
      "for zpath in sorted(root.glob('*-loops.zip')):",
      "    mjml = root / zpath.name.replace('-loops.zip', '.mjml')",
      "    with zipfile.ZipFile(zpath) as zf:",
      "        names = zf.namelist()",
      "        if names != ['index.mjml']:",
      "            bad.append(f'{zpath.name}: entries {names}')",
      "            continue",
      "        packed = zf.read('index.mjml')",
      "    if packed != mjml.read_bytes():",
      "        bad.append(f'{zpath.name} index.mjml differs from {mjml.name}')",
      "if bad:",
      "    print('\\n'.join(bad))",
      "    sys.exit(1)",
    ].join("\n"),
  ],
  { encoding: "utf8" },
);
assert.equal(zipDiffs, "");

console.log("records email checks passed");
