/**
 * Why this exists:
 * Arizona stores "Complaint;Compliance (Annual)" and the page used to print
 * "Complaint Investigation" for every one of those visits. A family reading
 * Yuma Senior Living was told the file was seven complaint investigations.
 * Four of those visits were also annual compliance inspections. The citation
 * count stays. The same collapse is in Missouri, Illinois, Colorado, CMS
 * health surveys, and Oregon's comma-separated survey types.
 *
 * Run: npx tsx scripts/test_visit_labels.ts
 */
import assert from "node:assert/strict";
import { freshenTourQuestions } from "../src/lib/facility/tourQuestions";
import {
  combinedVisitNote,
  describeVisit,
  lastInspectionKindNote,
  summarizeVisitKinds,
  visitKindLabel,
  withArticle,
} from "../src/lib/facility/visitLabel";

const yumaAnnual = {
  is_complaint: true,
  inspection_type: "complaint",
  raw_data: { inspection_type_raw: "Complaint;Compliance (Annual)" },
};
const yumaComplaint = {
  is_complaint: true,
  inspection_type: "complaint",
  raw_data: { inspection_type_raw: "Complaint" },
};

assert.equal(visitKindLabel(yumaAnnual), "Complaint and Compliance (Annual)");
assert.equal(
  lastInspectionKindNote("Complaint and Compliance (Annual)", true),
  " (complaint and compliance (annual))",
);
assert.equal(lastInspectionKindNote("Complaint Investigation", true), " (complaint)");
assert.equal(lastInspectionKindNote("Annual Compliance Visit", false), "");
assert.equal(describeVisit(yumaAnnual).combined, true);
assert.equal(describeVisit(yumaAnnual).alsoPhrase, "annual compliance inspections");
assert.equal(visitKindLabel(yumaComplaint), "Complaint Investigation");
assert.equal(describeVisit(yumaComplaint).combined, false);
assert.equal(
  visitKindLabel({
    is_complaint: false,
    inspection_type: "routine",
    raw_data: { inspection_type_raw: "Compliance (Annual)" },
  }),
  "Annual Compliance Visit",
);
assert.equal(
  visitKindLabel({
    is_complaint: false,
    inspection_type: "routine",
    raw_data: { inspection_type_raw: "Compliance (Annual);Initial Monitoring" },
  }),
  "Compliance (Annual) and Initial Monitoring",
);
assert.equal(
  describeVisit({
    is_complaint: false,
    inspection_type: "routine",
    raw_data: { inspection_type_raw: "Compliance (Annual);Initial Monitoring" },
  }).combined,
  false,
);

assert.equal(
  visitKindLabel({
    is_complaint: true,
    inspection_type: "routine",
    raw_data: { survey_category: "COMPLAINT INVESTIGATION, STATE LICENSURE" },
  }),
  "Complaint investigation and State licensure",
);

assert.equal(
  visitKindLabel({
    is_complaint: true,
    inspection_type: "complaint",
    raw_data: {
      survey_subtype:
        "7D COI = Complaint Original Investigation; 30D COI = Complaint Original Investigation",
    },
  }),
  "Complaint Investigation",
);
assert.equal(
  visitKindLabel({
    is_complaint: true,
    inspection_type: "complaint",
    raw_data: {
      survey_subtype:
        "7D COI = Complaint Original Investigation; 7D FRI  = Facility Reported Incident",
    },
  }),
  "Complaint investigation and Facility-reported incident",
);
assert.equal(
  visitKindLabel({
    is_complaint: false,
    inspection_type: "facility_reported_incident",
    raw_data: {
      survey_subtype:
        "7D FRI  = Facility Reported Incident; 30D FRI = Facility Reported Incident",
    },
  }),
  "Facility-reported incident",
);

assert.equal(
  visitKindLabel({
    is_complaint: true,
    inspection_type: "Licensure and Licensure Complaint (Combined)",
  }),
  "Licensure and Licensure Complaint (Combined)",
);
assert.equal(
  visitKindLabel({
    is_complaint: true,
    inspection_type: "Survey · 23B948|XLPE11|OONO",
  }),
  "Survey and complaint investigation",
);
assert.equal(
  visitKindLabel({
    is_complaint: true,
    inspection_type: "Health",
  }),
  "Health survey and complaint investigation",
);

assert.equal(
  visitKindLabel({
    is_complaint: false,
    inspection_type: "Re-Licensure, Recertification, State Licensure",
  }),
  "Re-Licensure, Recertification, and State Licensure",
);
assert.equal(
  describeVisit({
    is_complaint: false,
    inspection_type: "Re-Licensure, Recertification, State Licensure",
  }).combined,
  false,
);
assert.equal(
  visitKindLabel({ is_complaint: false, inspection_type: "Re-Licensure" }),
  "Annual Compliance Visit",
);
assert.equal(
  visitKindLabel({ is_complaint: false, inspection_type: "Kitchen" }),
  "Annual Compliance Visit",
);

assert.equal(
  visitKindLabel({ is_complaint: false, inspection_type: "complaint" }),
  "Complaint Investigation",
);
assert.equal(
  visitKindLabel({ is_complaint: true, inspection_type: "standard" }),
  "Complaint Investigation",
);

const yuma = summarizeVisitKinds([
  yumaAnnual,
  yumaAnnual,
  yumaAnnual,
  yumaAnnual,
  yumaComplaint,
  yumaComplaint,
  yumaComplaint,
]);
assert.equal(yuma.complaintOnly, 3);
assert.equal(yuma.combined, 4);
assert.equal(
  combinedVisitNote(yuma.combined, yuma.alsoPhrase, yuma.alsoSingular),
  "4 of those visits were also annual compliance inspections.",
);
assert.equal(
  combinedVisitNote(1, "annual compliance inspections", "an annual compliance inspection"),
  "1 of those visits was also an annual compliance inspection.",
);

const mixed = summarizeVisitKinds([
  yumaAnnual,
  {
    is_complaint: true,
    inspection_type: "routine",
    raw_data: { survey_category: "COMPLAINT INVESTIGATION, STATE LICENSURE" },
  },
]);
assert.equal(mixed.combined, 2);
assert.equal(mixed.alsoPhrase, null);
assert.equal(
  combinedVisitNote(mixed.combined, mixed.alsoPhrase, mixed.alsoSingular),
  "2 of those visits list more than one official visit type.",
);

const tours = freshenTourQuestions([], {
  agencyShort: "ADHS",
  stateCode: "AZ",
  lastVisitLabel: "September 8, 2026",
  lastVisitIsComplaint: true,
  lastVisitKind: "a complaint and compliance (annual)",
  complaintsInWindow: 3,
  combinedInWindow: 4,
  combinedAlsoPhrase: "annual compliance inspections",
  combinedAlsoSingular: "an annual compliance inspection",
  windowCitations: 3,
  basisRecorded: false,
});
assert.equal(tours.length, 3);
assert.equal(
  tours[0],
  "ADHS's most recent visit on file was September 8, 2026 (a complaint and compliance (annual)). Can you share that report?",
);
assert.equal(
  tours[1],
  "ADHS lists 4 visits in the last 3 years that were also annual compliance inspections. What changed after them?",
);
assert.equal(
  tours[2],
  "ADHS lists 3 complaint investigations in the last 3 years. What changed after them?",
);
assert.equal(
  tours.some((question) => question.includes("7 complaint")),
  false,
);

assert.equal(
  visitKindLabel({ is_complaint: false, inspection_type: "CHOW, LICENSURE" }),
  "change of ownership and Licensure",
);
assert.equal(withArticle("CHOW and licensure"), "a change of ownership and licensure");
assert.equal(withArticle("Change of ownership"), "a change of ownership");

console.log("visit labels: ok");
