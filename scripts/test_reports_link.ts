/**
 * Why this exists:
 * The profile hero linked every inspected home to `/inspections`, but that
 * page is noindex when it has no printable findings. Thousands of links to
 * noindex pages spend Google's crawl on pages it will drop. The hero now
 * links only when the page is worth opening: it prints findings, it holds
 * visits the profile does not show, or the profile's record read failed and
 * that page may still load it. The page's own noindex rule and the hero use
 * the same findings test, so they cannot drift apart.
 *
 * Run: npm run test:reports-link
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { AppRouterContext } from "next/dist/shared/lib/app-router-context.shared-runtime";
import { FacilityNextSteps } from "../src/components/facility/profile/FacilityHero.tsx";
import {
  hasPrintableFindings,
  linksToFullReports,
} from "../src/components/facility/profile/inspectionBlocks.tsx";
import type { DeficiencyRow, InspectionRow } from "../src/lib/facility/loadFacilityProfile.ts";

function visit(id: string, extra: Partial<InspectionRow> = {}): InspectionRow {
  return { id, is_complaint: false, raw_data: {}, narrative_summary: null, ...extra } as InspectionRow;
}

function citation(inspectionId: string, code: string): DeficiencyRow {
  return { id: `${inspectionId}-${code}`, inspection_id: inspectionId, code } as DeficiencyRow;
}

function home(opts: {
  visits: InspectionRow[];
  defs?: DeficiencyRow[];
  olderWindowVisits?: number;
  degraded?: boolean;
}) {
  const deficienciesByInspection = new Map<string, DeficiencyRow[]>();
  for (const def of opts.defs ?? []) {
    deficienciesByInspection.set(def.inspection_id, [...(deficienciesByInspection.get(def.inspection_id) ?? []), def]);
  }
  return {
    inspections: opts.visits,
    deficienciesByInspection,
    olderWindowVisits: opts.olderWindowVisits ?? 0,
    degraded: opts.degraded ?? false,
  };
}

// A clean home: visits on file, nothing the reports page would print.
const clean = home({ visits: [visit("a"), visit("b")] });
assert.equal(hasPrintableFindings(clean), false);
assert.equal(linksToFullReports(clean), false, "clean home does not link to a noindex reports page");

// Header rows (F0000) are not citations, so they print nothing either.
const headerOnly = home({ visits: [visit("a")], defs: [citation("a", "F0000")] });
assert.equal(linksToFullReports(headerOnly), false, "a survey header row is not a finding");

// A real citation, an inspector narrative, or a substantiated complaint all print.
assert.equal(linksToFullReports(home({ visits: [visit("a")], defs: [citation("a", "87411")] })), true);
assert.equal(
  linksToFullReports(home({ visits: [visit("a", { raw_data: { narrative: "Staff did not..." } } as Partial<InspectionRow>)] })),
  true,
);
assert.equal(
  linksToFullReports(
    home({ visits: [visit("a", { is_complaint: true, raw_data: { outcome: "Substantiated" } } as Partial<InspectionRow>)] }),
  ),
  true,
);

// More window visits than the profile loaded: the reports page holds rows the profile cannot see.
assert.equal(linksToFullReports(home({ visits: [visit("a")], olderWindowVisits: 3 })), true);

// The profile's record read failed: keep the link, the reports page may still load the record.
assert.equal(linksToFullReports(home({ visits: [], degraded: true })), true);

const router = { back() {}, forward() {}, refresh() {}, push() {}, replace() {}, prefetch() {} };
function steps(linksToReports: boolean): string {
  return renderToStaticMarkup(
    createElement(
      AppRouterContext.Provider,
      { value: router as never },
      createElement(FacilityNextSteps, {
        inspectionRows: 4,
        linksToReports,
        inspectionsHref: "/arizona/chandler/example-home/inspections",
        cityHref: "/arizona/chandler",
        cityName: "Chandler",
      }),
    ),
  );
}
assert.doesNotMatch(steps(false), /Full citation reports|\/inspections/);
assert.match(steps(false), /View inspection record/, "the on-page record link stays");
assert.match(steps(false), /Compare homes in Chandler/);
assert.match(steps(true), /href="\/arizona\/chandler\/example-home\/inspections"/);

// The reports page decides noindex with the same helper the hero uses.
const reportsPage = readFileSync("src/app/[state]/[city]/[facility]/inspections/page.tsx", "utf8");
assert.match(reportsPage, /!hasPrintableFindings\(result\)/);
assert.doesNotMatch(reportsPage, /function hasPrintableFindings/, "no second copy of the findings test");
const hero = readFileSync("src/components/facility/profile/FacilityHero.tsx", "utf8");
assert.match(hero, /linksToReports=\{linksToFullReports\(profile\)\}/);

console.log("test_reports_link: ok");
