/**
 * Why these checks exist:
 * A deficiency row is not always a citation. F0000, M0000, and K0000 are
 * survey headers. C0010 is a comment-only row. M9999 is an empty Oregon
 * index block. Lebanon Veterans Home was showing 103 rows when 64 were
 * citations. A null or empty code stays in the count, because uncoded rows
 * are counted today.
 *
 * Run: npm run test:countable-citation
 */
import assert from "node:assert/strict";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { FacilityFullInspections } from "../src/components/facility/profile/FacilityFullInspections";
import {
  citationSummaryFromCounts,
  summarizeCitationWindow,
} from "../src/lib/facility/citationWindow";
import {
  EXCLUDED_CITATION_CODES,
  HEADER_CITATION_CODE_PATTERN,
  isCountableCitation,
} from "../src/lib/facility/countableCitation";
import type { FacilityProfile, InspectionRow } from "../src/lib/facility/loadFacilityProfile";
import { texasRecentResultsUnpublished } from "../src/lib/facility/texasRecord";

assert.equal(EXCLUDED_CITATION_CODES.includes("C0010"), true);
assert.equal(EXCLUDED_CITATION_CODES.includes("M9999"), true);
assert.equal(HEADER_CITATION_CODE_PATTERN.test("F0000"), true);

for (const code of ["F0000", "M0000", "K0000", "C0010", "M9999"]) {
  assert.equal(isCountableCitation(code), false, code);
}
for (const code of ["F0582", "F0684", "Z0142", null, undefined, ""]) {
  assert.equal(isCountableCitation(code), true, String(code));
}
assert.equal(isCountableCitation("  f0000 "), false);
assert.equal(isCountableCitation(" m9999"), false);
assert.equal(isCountableCitation("c0010  "), false);
assert.equal(isCountableCitation("  z0142 "), true);
assert.equal(isCountableCitation("   "), true);
// 00000 is not a letter header. The head-count filter must not use like._0000.
assert.equal(isCountableCitation("00000"), true);

const TODAY = "2026-12-03";

function visit(id: string): InspectionRow {
  return {
    id,
    inspection_date: "2026-06-01",
    inspection_type: "routine",
    is_complaint: false,
    complaint_id: null,
    total_deficiency_count: null,
    narrative_summary: null,
    source_url: null,
    source_event_id: null,
    source_agency: "OR-DHS",
    raw_data: null,
    datePrecision: "day",
  };
}

function row(inspectionId: string, code: string) {
  return { inspection_id: inspectionId, code, class: null };
}

const mixed = summarizeCitationWindow({
  inspections: [{ id: "mixed", inspection_date: "2026-06-01", is_complaint: false }],
  deficiencies: [row("mixed", "F0582"), row("mixed", "F0684"), row("mixed", "M9999")],
  stateCode: "OR",
  today: TODAY,
});
assert.equal(mixed.citations, 2);
assert.equal(mixed.inspections, 1);

const headerOnly = summarizeCitationWindow({
  inspections: [{ id: "header", inspection_date: "2026-06-01", is_complaint: false }],
  deficiencies: [row("header", "F0000"), row("header", "M9999")],
  stateCode: "OR",
  today: TODAY,
});
assert.equal(headerOnly.citations, 0);

const totals = citationSummaryFromCounts(
  {
    windowInspections: 7,
    windowComplaints: 0,
    windowDeficiencies: mixed.citations + headerOnly.citations,
    windowTypeA: 0,
    windowTypeB: 0,
    substantiatedWithoutRows: 0,
  },
  "OR",
);
assert.equal(totals.citations, 2);
assert.equal(totals.inspections, 7);

const gap = summarizeCitationWindow({
  inspections: [
    {
      id: "gap",
      inspection_date: "2026-06-01",
      is_complaint: true,
      raw_data: { outcome: "Substantiated" },
    },
  ],
  deficiencies: [row("gap", "M9999")],
  stateCode: "OR",
  today: TODAY,
});
assert.equal(gap.substantiatedWithoutRows, 1);
assert.equal(gap.citations, 1);

const mixedVisit = visit("mixed");
const headerVisit = visit("header");
const markup = renderToStaticMarkup(
  createElement(FacilityFullInspections, {
    profile: {
      inspections: [mixedVisit, headerVisit],
      deficienciesByInspection: new Map([
        [
          "mixed",
          ["F0582", "F0684", "M9999"].map((code, index) => ({
            id: `m${index}`,
            inspection_id: "mixed",
            class: null,
            code,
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
          })),
        ],
        [
          "header",
          ["F0000", "M9999"].map((code, index) => ({
            id: `h${index}`,
            inspection_id: "header",
            class: null,
            code,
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
          })),
        ],
      ]),
      totals: {
        inspections: totals.inspections,
        deficiencies: totals.citations,
        typeA: 0,
      },
      hiddenOlderCount: 0,
      oldestHiddenYear: null,
      hasRealInspectionText: true,
      olderWindowVisits: 0,
      windowComplaints: 0,
      cfg: {
        formatSeverityTag: () => null,
        regulatorPortalUrl: null,
      },
      facility: {
        id: "home",
        name: "Example Home",
        state_code: "OR",
        city_slug: "lebanon",
        slug: "example-home",
        last_inspection_date: "2026-06-01",
      },
      latestInspection: { date: "2026-06-01", precision: "day" },
      state: { slug: "oregon" },
    } as unknown as FacilityProfile,
  }),
);

assert.match(markup, /2 findings/);
assert.match(markup, /No findings/);
assert.doesNotMatch(markup, /3 findings/);
assert.doesNotMatch(markup, /1 finding/);
assert.match(markup, /text-ink">\s*7\s*</);
assert.match(markup, /text-ink">\s*2\s*</);

// Texas still withholds a zero when nothing was published. This file does not change that.
assert.equal(texasRecentResultsUnpublished("TX", 0, 0), true);
assert.equal(texasRecentResultsUnpublished("OR", 1, 0), false);

console.log("test_countable_citation: ok");
