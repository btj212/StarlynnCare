/**
 * Why this exists:
 * The brief at the top of a home's inspections page picks findings, quotes them
 * and says what the record leaves out. Each case below is a shape found in the
 * live data on December 26, 2026, and most of them printed something untrue
 * before: a stopped inspection read "No findings", our own summary read
 * "Verbatim citation text", and Washington findings carried a level the state
 * does not use.
 *
 * Run: npm run test:record-brief
 */
import assert from "node:assert/strict";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { RecordBrief } from "../src/components/facility/profile/RecordBrief.tsx";
import { citationTextKind, isRuleCode, prefixedRuleCode } from "../src/lib/facility/citationTextKind.ts";
import { contractReviewTerms } from "../src/lib/facility/contractReview.ts";
import type { DeficiencyRow, InspectionRow } from "../src/lib/facility/loadFacilityProfile.ts";
import { recordIntro, recordText } from "../src/lib/facility/recordText.ts";
import { VisitHeading } from "../src/components/facility/profile/inspectionBlocks.tsx";
import { buildRecordBrief, findingText, topicHeading } from "../src/lib/facility/recordBrief.ts";
import { unfinishedInspectionSentence } from "../src/lib/facility/unfinishedInspection.ts";
import { getStateProfileConfig } from "../src/lib/states/profileConfig.ts";

const TODAY = "2026-12-26";

function visit(id: string, date: string, over: Partial<InspectionRow> = {}): InspectionRow {
  return {
    id,
    inspection_date: date,
    inspection_type: "inspection",
    is_complaint: false,
    complaint_id: null,
    total_deficiency_count: null,
    narrative_summary: null,
    source_url: "https://example.gov/report",
    source_event_id: null,
    source_agency: null,
    raw_data: null,
    datePrecision: "day",
    ...over,
  };
}

function finding(id: string, visitId: string, over: Partial<DeficiencyRow> = {}): DeficiencyRow {
  return {
    id,
    inspection_id: visitId,
    class: null,
    code: null,
    severity: null,
    scope: null,
    scope_severity_code: null,
    immediate_jeopardy: false,
    description: null,
    inspector_narrative: null,
    state_severity_raw: null,
    is_repeat: false,
    plan_of_correction: null,
    civil_money_penalty: null,
    status: null,
    ...over,
  };
}

function brief(state: string, visits: InspectionRow[], defs: DeficiencyRow[], type: string | null = null) {
  const byVisit = new Map<string, DeficiencyRow[]>();
  for (const def of defs) byVisit.set(def.inspection_id, [...(byVisit.get(def.inspection_id) ?? []), def]);
  return buildRecordBrief({
    inspections: visits,
    deficienciesByInspection: byVisit,
    cfg: getStateProfileConfig(state, type),
    stateCode: state,
    stateName: state,
    hiddenNewestYear: null,
    today: TODAY,
  });
}

// ─── A stopped California inspection ─────────────────────────────

const ca = (narrative: string) => unfinishedInspectionSentence("CA", visit("v", "2026-11-23", { raw_data: { narrative } }));

for (const stopped of [
  "LPA unable to complete Annual Inspection. Annual Continuation Visit to be conducted at a later date.",
  "Due to time constraints, a return visit on a subsequent day is needed to complete the annual inspection.",
  "1 2 3 4 5 6 7 8 Due to time constraints the LPA will return at a later date to complete the annual.",
  "Based on today\u2019s visit, this annual inspection will require a continuation visit.",
  "Due to time constraints the annual inspection was not completed.",
]) {
  assert.ok(ca(stopped), `should read as not finished: ${stopped}`);
}
for (const done of [
  "LPA conducted an unannounced continuation of the required One year inspection.",
  "LPA arrived unannounced to continue the annual required inspection that was started on 3/28/25.",
  "The Pre-licensing inspection is incomplete and the applicant will return documents.",
  "Staff annual training was not complete and emergency drills were not conducted.",
  "No deficiencies were cited during today's inspection.",
  "A return visit was conducted to complete the annual inspection.",
  "LPA returned for an additional visit to complete the annual inspection.",
]) {
  assert.equal(ca(done), null, `should not read as unfinished: ${done}`);
}
assert.equal(ca("1 2 3 4 5 6 LPA unable to complete Annual Inspection."), "LPA unable to complete Annual Inspection.");
assert.equal(
  unfinishedInspectionSentence("AZ", visit("v", "2026-01-01", { raw_data: { narrative: "unable to complete the inspection." } })),
  null,
);

const stopped = brief(
  "CA",
  [visit("a", "2026-11-23", { raw_data: { narrative: "LPA unable to complete Annual Inspection." } })],
  [],
);
assert.match(stopped.facts[0].value, /not finished$/);
assert.match(stopped.gaps[0].text, /was not finished.*No later visit is on file/);

// ─── Which findings come first ───────────────────────────────────

const mixed = brief(
  "CA",
  [visit("new", "2026-06-01"), visit("mid", "2025-06-01"), visit("old", "2024-06-01")],
  [
    finding("newest", "new", { code: "87303(a)", class: "Type B", inspector_narrative: "The bathroom floor was not clean, safe or in good repair." }),
    finding("rep1", "mid", { code: "87465(a)(4)", class: "Type B", inspector_narrative: "One resident did not receive a medication on two days." }),
    finding("rep2", "old", { code: "87465(a)(4)", class: "Type B", inspector_narrative: "The medication cart was left open in the hallway overnight." }),
    finding("serious", "old", { code: "87705(b)", class: "Type A", inspector_narrative: "Resident eloped from the facility and was found by police." }),
  ],
);
assert.deepEqual(mixed.findings.map((f) => f.id), ["serious", "rep1", "newest"]);
assert.equal(mixed.findings[0].level?.meaning, "immediate risk to residents");
assert.equal(mixed.findings[1].repeatVisits, 2);
assert.equal(mixed.otherFindings, 1);
assert.match(mixed.findingsRule ?? "", /most serious level the inspectors gave/);

// ─── Text ────────────────────────────────────────────────────────

const text = (narrative: string, description: string | null = null) =>
  findingText({ inspector_narrative: narrative, description });
assert.equal(
  text("record review, facility did not comply with the section cited above and did not ensure an order was in place.",
    "87465 (4) assist residents. This requirement was not met as evidenced by: Based on interviews conducted and")?.text,
  "\u2026did not ensure an order was in place.",
);
// Cutting here would turn "did not comply in reporting" into "reporting".
assert.match(
  text("Based on interview the Licensee did not comply with the section cited above in reporting R1's incidents to the state.")?.text ?? "",
  /did not comply/,
);
assert.deepEqual(
  text("Based on record review, the licensee did not comply with the section cited above which poses a potential health risk to persons in care.", "Staff shall complete twenty hours of training each year."),
  { text: "Staff shall complete twenty hours of training each year.", ruleOnly: true },
);
assert.equal(text(".4010-GV-$500"), null);
assert.equal(topicHeading("The licensee failed to ensure an individual abuse prevention plan was developed."), null);

// Serious words come only from the finding itself.
for (const [words, heading] of [
  ["Employees shall use effective hair restraints to prevent the contamination of food.", "Food"],
  ["A bottle of hand sanitizer was unlocked in the memory care dining room.", "Unlocked hazards"],
  ["A binder containing personal information of residents receiving hospice care was open.", "Visits and privacy"],
  ["The manager failed to document the suspected abuse, neglect or exploitation.", "Reporting suspected abuse"],
  ["Two incidents of resident abuse were observed and were not reported to the state.", "Reporting suspected abuse"],
  ["One resident struck another resident in the head.", "Abuse or neglect"],
  ["Staff physically restrained a resident during care without authorization.", "Restraint or seclusion"],
  ["The facility restrained its use of confining the resident to their apartment, restricting visitors.", "Restraint or seclusion"],
  ["The residence failed to complete a risk assessment of all hazards and preparedness measures.", "Fire and emergency plans"],
] as const) {
  assert.equal(topicHeading(words), heading, words);
}

// ─── Complaints and routine inspections ──────────────────────────

const complaints = brief(
  "CA",
  [
    visit("flagged", "2026-05-01", { inspection_type: "complaint", is_complaint: true, raw_data: { outcome: "Unsubstantiated" } }),
    visit("unflagged", "2026-04-01", { inspection_type: "other", raw_data: { outcome: "Mixed" } }),
    visit("managed", "2026-03-01", { raw_data: { narrative: "LPA conducted a case management visit to follow up." } }),
    visit("annual", "2026-02-01", { raw_data: { narrative: "LPA arrived to conduct the required 1 Year inspection." } }),
  ],
  [],
);
const factValue = (from: typeof complaints, label: RegExp) => from.facts.find((f) => label.test(f.label))?.value;
assert.equal(factValue(complaints, /Complaints/), "2 investigated, 1 with a claim the state substantiated");
assert.equal(factValue(complaints, /routine/), "February 1, 2026");
const colorado = brief(
  "CO",
  [
    visit("rv", "2026-05-01", { inspection_type: "Revisit: Licensure Complaint Survey", is_complaint: true }),
    visit("cs", "2026-02-01", { inspection_type: "Survey", is_complaint: true, raw_data: { complaint_findings: "Substantiated" } }),
  ],
  [],
);
assert.equal(factValue(colorado, /Complaints/), "1 complaint visit, 1 with a claim the state substantiated");

const arizona = brief(
  "AZ",
  [visit("az", "2026-02-01", { inspection_type: "complaint", is_complaint: true, raw_data: { status: "Complete" } })],
  [],
);
assert.equal(factValue(arizona, /Complaints/), "1 complaint visit");

// Yuma Senior Living, December 31, 2026: seven visits, four of them typed "Complaint;Compliance (Annual)" by the
// state. "7 complaint visits" alone said every visit was a complaint and nothing else.
const azVisit = (id: string, date: string, type: string) =>
  visit(id, date, { inspection_type: "complaint", is_complaint: true, source_agency: "AZ-ADHS", raw_data: { inspection_type_raw: type } });
const yumaBoth = "Complaint;Compliance (Annual)";
const yuma = brief(
  "AZ",
  [
    azVisit("y1", "2026-09-08", yumaBoth),
    azVisit("y2", "2026-04-08", "Complaint"),
    azVisit("y3", "2026-01-05", "Complaint"),
    azVisit("y4", "2025-11-18", "Complaint"),
    azVisit("y5", "2025-08-26", yumaBoth),
    azVisit("y6", "2025-04-29", yumaBoth),
    azVisit("y7", "2024-03-11", yumaBoth),
  ],
  [],
);
assert.equal(factValue(yuma, /Complaints/), "7 complaint visits (4 also routine inspections)");
assert.equal(
  factValue(brief("AZ", [azVisit("z", "2026-02-01", yumaBoth)], []), /Complaints/),
  "1 complaint visit (1 also a routine inspection)",
);

const minnesota = brief(
  "MN",
  [visit("m", "2024-02-14", { inspection_type: "complaint", is_complaint: true, raw_data: { status: "SUBSTANTIATED" }, narrative_summary: "A complaint investigation found that the facility neglected a resident." })],
  [finding("ms", "m", { code: "MN-SUBST", inspector_narrative: "MDH substantiated maltreatment or licensing violation finding" })],
);
assert.match(minnesota.findings[0].text ?? "", /neglected a resident/);
assert.equal(minnesota.findings[0].rule, null);

const illinois = brief(
  "IL",
  [visit("i", "2026-02-05", { source_url: null })],
  [finding("gv", "i", { code: "295.6010", severity: 1, state_severity_raw: "General Violation", civil_money_penalty: 2500, description: ".6010-GV-$2500" })],
);
assert.equal(illinois.findings[0].level?.label, "General Violation");
assert.equal(illinois.findings[0].fine, 2500);
assert.match(illinois.findings[0].lookupUrl ?? "", /illinois\.gov/);

const missouri = brief("MO", [visit("o", "2026-02-05")], [finding("mo", "o", { code: "4754", severity: 2, description: "The facility shall develop an individualized service plan for each resident. II/III" })]);
assert.equal(missouri.findings[0].level?.label, "Class II or III");
assert.doesNotMatch(missouri.findings[0].text ?? "", /II/);
assert.equal(missouri.findings[0].rule, "Tag 4754");

// The class column holds the class when the rule text does not end in one.
const moStored = brief("MO", [visit("o", "2026-02-05")], [finding("mo", "o", { code: "4754", class: "Class II", description: "The facility shall develop an individualized service plan." })]);
assert.equal(moStored.findings[0].level?.label, "Class II");
const mnRaw = brief("MN", [visit("m", "2026-02-05")], [finding("mn", "m", { code: "1290", state_severity_raw: "SS=J", inspector_narrative: "The licensee failed to assess the resident after a fall." })]);
assert.equal(mnRaw.findings[0].level?.label, "Level 4");
const coMixed = brief("CO", [visit("c", "2026-02-01", { is_complaint: true, raw_data: { complaint_findings: "Unsubstantiated\n\nSubstantiated" } })], []);
assert.equal(factValue(coMixed, /Complaints/), "1 complaint visit, 1 with a claim the state substantiated");

// Colorado files one visit as a row for each rule set. The rows are one visit, and one tag on both is not a repeat.
const coSplit = brief(
  "CO",
  [
    visit("l", "2025-08-06", { source_agency: "CO-CDPHE", inspection_type: "Licensure Complaint", is_complaint: true, raw_data: { complaint_findings: "Unsubstantiated" } }),
    visit("k", "2025-08-06", { source_agency: "CO-CDPHE", inspection_type: "Licensure Complaint \u00b7 23049P|HGVX11|0G1O", is_complaint: true, raw_data: { complaint_findings: "Substantiated" } }),
    visit("n", "2025-03-01", { source_agency: "CO-CDPHE", inspection_type: "Licensure Complaint", is_complaint: true }),
  ],
  [finding("t1", "l", { code: "1202" }), finding("t2", "k", { code: "1202" })],
);
assert.equal(
  factValue(coSplit, /Complaints/),
  "2 complaint visits, 1 with a claim the state substantiated, 1 with no outcome on file",
);
assert.equal(coSplit.findings[0].repeatVisits, 1);

// Three Colorado homes as stored on January 1, 2027. "Licensure and Licensure Complaint (Combined)" is a relicensure
// survey in the inspector's own words and was left out of the routine count. MLS also has the reverse: a visit typed
// "State Licensure Survey" that the inspector describes as a complaint investigation only.
const coVisit = (date: string, type: string, comments = "") =>
  visit(`${date} ${type}`, date, {
    source_agency: "CO-CDPHE",
    inspection_type: type,
    is_complaint: /complaint/i.test(type),
    raw_data: { inspection_comments: comments },
  });
const harvard = brief(
  "CO",
  [
    coVisit("2026-11-03", "Revisit: Licensure Complaint, State Licensure Survey"),
    coVisit("2026-06-03", "Licensure Complaint, State Licensure Survey", "A relicensure survey with complaint #CO41774 was completed on 6/3/26."),
    coVisit("2025-12-09", "Licensure Complaint", "A licensure complaint, prompted by #CO39318 and #CO40086, was completed on 12/9/2025."),
    coVisit("2024-12-04", "Licensure and Licensure Complaint (Combined)"),
    coVisit("2024-12-04", "Licensure and Licensure Complaint (Combined) \u00b7 230428|3XOP11|93NB", "A relicensure survey with complaints #CO33481 and #CO38339 was completed on 12/4/24."),
  ],
  [],
);
assert.equal(factValue(harvard, /Complaints/), "3 complaint visits (2 also routine inspections)");
assert.equal(factValue(harvard, /routine/), "June 3, 2026");

const mls = brief(
  "CO",
  [
    coVisit("2026-08-13", "Licensure Complaint, State Licensure Survey", "A complaint investigation, prompted by #CO42758, was completed on 8/13/2026. No deficiencies were cited."),
    coVisit("2026-08-11", "Licensure Complaint Survey", "A licensure complaint, prompted by #CO42755, was completed on 8/11/26."),
    coVisit("2025-04-10", "State Certification and State Certification Complaint (Combined)", "A recertification survey with complaint #CO39573 was completed on 4/10/25."),
    coVisit("2025-04-10", "Licensure and Licensure Complaint (Combined)", "A relicensure survey with complaint #CO39612 and #CO39572 was completed on 4/10/25."),
    coVisit("2024-07-24", "CHOW and Licensure Complaint (Combined)", "A licensure complaint, prompted by #CO32055 and #CO33124, was completed on 7/24/24."),
  ],
  [],
);
assert.equal(factValue(mls, /Complaints/), "4 complaint visits (1 also a routine inspection)");
assert.equal(factValue(mls, /routine/), "April 10, 2025");

const harborCove = brief(
  "CO",
  [
    coVisit("2026-03-19", "CHOW and Licensure (Re-licensure) and Licensure Complaint (Combined)", "A relicensure survey with complaint #CO39314 was completed on 3/19/26."),
    coVisit("2024-12-10", "Licensure Complaint", "A licensure complaint, prompted by #CO38537, was completed on 12/10/24."),
    coVisit("2024-01-23", "Licensure and Licensure Complaint (Combined)", "A relicensure survey with complaints #CO29980, #CO29982 was completed on 1/23/24."),
  ],
  [],
);
assert.equal(factValue(harborCove, /Complaints/), "3 complaint visits (2 also routine inspections)");

// A certification survey alone counts too. A first survey is typed "Initial" and is not a routine one here.
assert.equal(
  factValue(brief("CO", [coVisit("2025-04-10", "State Certification and State Certification Complaint (Combined)")], []), /Complaints/),
  "1 complaint visit (1 also a routine inspection)",
);
assert.equal(
  factValue(brief("CO", [coVisit("2022-04-15", "Initial Licensure, Licensure Complaint Survey")], []), /Complaints/),
  "1 complaint visit",
);

// ─── Whose words, and whose level ────────────────────────────────

const kind = (stateCode: string, code: string) =>
  citationTextKind({ stateCode, code, inspectorNarrative: "Any text", ruleOnlyState: false });
assert.equal(kind("PA", "55 Pa Code \u00a7 2600.171"), "summary");
assert.equal(kind("PA", "F0689"), "inspector");
assert.equal(kind("MN", "MN-SUBST"), "summary");
assert.equal(kind("CA", "87303(a)"), "inspector");
assert.equal(prefixedRuleCode("F", "F0689"), "F0689");
assert.equal(prefixedRuleCode("A.A.C. \u00a7 R", "R9-10-806.A.1"), "A.A.C. \u00a7 R9-10-806.A.1");
assert.equal(prefixedRuleCode("22 CCR \u00a7", "87303(a)"), "22 CCR \u00a787303(a)");
assert.equal(isRuleCode("__wa_c4d43d903fa56abaa84f8238ba8cc7c7"), false);
assert.equal(isRuleCode("a28427278bf7733b"), false);
assert.equal(isRuleCode("0430"), true);

const washington = brief(
  "WA",
  [visit("w", "2026-05-01", { inspection_type: "standard" })],
  [finding("wa", "w", { code: "WAC 388-78A-2210", state_severity_raw: "Type A", severity: 3, description: "Three residents did not get medications as prescribed." })],
);
assert.equal(washington.findings[0].level, null);
assert.equal(washington.findings[0].textKind, "summary");

const nursing = brief(
  "WA",
  [visit("n", "2026-05-01", { inspection_type: null, source_agency: "CMS" })],
  [
    finding("d", "n", { code: "F0656", scope_severity_code: "D", description: "Develop and implement a complete care plan for the resident." }),
    finding("g", "n", { code: "F0686", scope_severity_code: "G", description: "Provide appropriate pressure ulcer care and prevent new ulcers." }),
  ],
  "NH",
);
assert.equal(nursing.findings[0].id, "g");
assert.equal(nursing.findings[0].level?.meaning, "actual harm");
assert.ok(nursing.gaps.some((gap) => /not what happened/.test(gap.text)));

// ─── Missing is not clean ────────────────────────────────────────

const none = brief("WA", [], []);
assert.match(none.gaps[0].text, /missing evidence/);
const stale = brief("CA", [visit("s", "2025-10-01")], []);
assert.match(stale.facts[0].value, /14 months ago/);
assert.ok(stale.gaps.some((gap) => /14 months old/.test(gap.text)));
assert.ok(stale.gaps.some((gap) => /not proof of good care/.test(gap.text)));
const pdf = brief(
  "WA",
  [visit("p", "2026-10-01", { inspection_type: "standard" })],
  [finding("ptr", "p", { code: "a28427278bf7733b", description: "WA DSHS report: Inspections (10/2025)" })],
);
assert.equal(pdf.findings.length, 0);
assert.ok(pdf.gaps.some((gap) => /only as a link to a PDF/.test(gap.text)));
assert.ok(!pdf.gaps.some((gap) => /no citation on file/.test(gap.text)));
const oregon = brief("OR", [visit("o", "2026-10-01", { inspection_type: "Re-Licensure" })], [finding("x", "o", { code: "V6699", inspector_narrative: "Care plan was incomplete for one resident." })]);
assert.equal(oregon.findings.length, 0);
assert.ok(!oregon.gaps.some((gap) => /no citation on file/.test(gap.text)));

// ─── What the intro may say ──────────────────────────────────────

const intro = (state: string, visits: InspectionRow[], defs: DeficiencyRow[], type: string | null = null) => {
  const byVisit = new Map<string, DeficiencyRow[]>();
  for (const def of defs) byVisit.set(def.inspection_id, [...(byVisit.get(def.inspection_id) ?? []), def]);
  const text = recordText({ inspections: visits, deficienciesByInspection: byVisit, cfg: getStateProfileConfig(state, type) }, state);
  return { full: text.full, line: recordIntro(text, { name: "Test Home", city: "Town", stateCode: state }) };
};
const words = "One resident did not receive a medication on two days.";
const pointer = finding("ptr", "p", { code: "a28427278bf7733b", description: "WA DSHS report: Inspections (10/2025)" });

const caIntro = intro("CA", [visit("a", "2026-01-01")], [finding("f", "a", { code: "87465(a)", inspector_narrative: words })]);
assert.ok(caIntro.full);
assert.match(caIntro.line, /^These are the CDSS inspections of Test Home in Town, CA .* own words\.$/);
const paIntro = intro("PA", [visit("a", "2026-01-01")], [finding("f", "a", { code: "2600.171", inspector_narrative: words })]);
assert.ok(!paIntro.full);
assert.match(paIntro.line, /We summarized each finding from the state report/);
const paNursing = intro("PA", [visit("a", "2026-01-01", { source_agency: "CMS" })], [finding("f", "a", { code: "F0689", description: words })], "NH");
assert.match(paNursing.line, /CMS inspections.*the rule that was cited, not what the inspector saw/);
const moMixed = intro("MO", [visit("a", "2026-01-01")], [
  finding("f", "a", { code: "4754", inspector_narrative: words }),
  finding("g", "a", { code: "4755", description: "The facility shall keep records. III" }),
]);
assert.match(moMixed.line, /labeled as the inspector\u2019s own words or the rule that was cited/);
const waPdf = intro("WA", [visit("p", "2025-10-01"), visit("q", "2024-04-01")], [pointer, { ...pointer, id: "ptr2", inspection_id: "q" }]);
assert.ok(!waPdf.full);
assert.match(waPdf.line, /For 2 visits we have only a link to the state\u2019s PDF\.$/);
assert.doesNotMatch(waPdf.line, /own words|no citation|None of them/);
const waMixed = intro("WA", [visit("p", "2025-10-01"), visit("q", "2024-04-01")], [pointer, finding("s", "q", { code: "WAC 388-78A-2210", description: words })]);
assert.match(waMixed.line, /We summarized.*For one other visit we have only a link/);
assert.match(intro("WA", [], []).line, /We have no inspection of Test Home.*does not mean inspectors found nothing/);
assert.match(intro("AZ", [visit("a", "2026-01-01")], []).line, /None of them has a citation on file/);

const headingFor = (insp: InspectionRow, findingCount: number, pdfOnly: boolean, state = "CA") =>
  renderToStaticMarkup(createElement(VisitHeading, { insp, findingCount, pdfOnly, stateCode: state, cfg: getStateProfileConfig(state) }));
const stoppedVisit = visit("a", "2026-11-23", { raw_data: { narrative: "LPA unable to complete Annual Inspection." } });
assert.match(headingFor(stoppedVisit, 0, false), /Inspection not finished/);
assert.doesNotMatch(headingFor(stoppedVisit, 0, false), /No findings/);
assert.match(headingFor(stoppedVisit, 2, false), /2 findings \u00b7 inspection not finished/);
assert.match(headingFor(visit("p", "2025-10-01"), 0, true, "WA"), /Report held as a PDF only/);

// ─── Page and price ──────────────────────────────────────────────

const html = renderToStaticMarkup(createElement(RecordBrief, { brief: mixed, facilityId: "11111111-1111-1111-1111-111111111111", facilityName: "Test Home" }));
assert.match(html, /What to check before you decide/);
assert.match(html, /href="#inspection-old"/);
assert.match(html, /home=11111111-1111-1111-1111-111111111111/);
assert.match(html, /home=11111111-1111-1111-1111-111111111111#sample/);
assert.doesNotMatch(html, /undefined|NaN|\u2014/);

// ─── Pennsylvania reports that give the reason for the visit ─────

const read = { raw_data: { reader: "pa_lis_reader" } };
const renewal = visit("r", "2026-03-02", read);
const both = visit("b", "2025-03-02", { ...read, inspection_type: "License renewal, Complaint", is_complaint: true });
const monitoring = visit("m", "2026-06-02", { ...read, inspection_type: "monitoring" });
const pennsylvania = brief("PA", [monitoring, renewal, both], []);
const factOf = (label: string) => pennsylvania.facts.find((fact) => fact.label.startsWith(label))?.value ?? "";
assert.match(factOf("Last visit"), /monitoring/);
assert.match(factOf("Last routine inspection"), /March 2, 2026|Mar 2, 2026/);
assert.match(factOf("Complaints"), /1 also a routine inspection/);
const unmarked = /does not mark which visits began with a complaint/;
assert.ok(!pennsylvania.gaps.some((gap) => unmarked.test(gap.text)));
// One visit from the older reader, which gives no reason, brings the line back.
assert.ok(brief("PA", [visit("o", "2026-07-02"), renewal], []).gaps.some((gap) => unmarked.test(gap.text)));
assert.equal(contractReviewTerms(null), "Free for now. Not legal advice.");
assert.match(contractReviewTerms(79), /^\$79 for one agreement\. We email an invoice first/);

console.log("record brief: ok");
