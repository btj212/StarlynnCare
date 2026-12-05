/**
 * A profile must not print a number the data cannot support.
 *
 * Why this matters: a family reads "Severity 1.80, peer median 0.40" as
 * "this home is four times worse." That figure is only true when (a) the
 * state recorded a severity on the findings and (b) the home's bed count is
 * known. When severity is missing, every finding counts as weight 1, so the
 * "severity" figure is a raw count dressed as a judgment. When beds are
 * missing, the snapshot divides by 1 (`greatest(coalesce(beds, 1), 1)`), so
 * "per bed" is really "per home."
 *
 * Live examples (Dec 4 2026):
 *   - Every sampled Oregon profile prints a severity figure above the line
 *     "OR-DHS does not record a severity on these findings."
 *   - Every sampled Illinois profile has a blank bed count and still prints
 *     "weighted citations per bed."
 *
 * The control case keeps the figure where the data does support it, so this
 * test fails if the comparison is simply deleted everywhere.
 *
 * Run: npx tsx scripts/test_comparison_guards.ts
 */
import assert from "node:assert/strict";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { FacilityPeerRank } from "../src/components/facility/profile/FacilityPeerRank.tsx";
import type { FacilityProfile } from "../src/lib/facility/loadFacilityProfile.ts";
import { snapshotForProfile } from "../src/lib/facility/snapshotPublic.ts";

const SEVERITY_CAPTION = /weighted citations per bed/i;

function snapshot(severityMeasured: boolean) {
  return snapshotForProfile({
    has_inspections: true,
    severity_measured: severityMeasured,
    peer_set: { n: 40, fallback_level: 0, definition: "test" },
    metrics: {
      severity: { value: 1.8, percentile: severityMeasured ? 30 : null, peer_median: 0.4 },
      repeats: { value: 0.1, percentile: 50, peer_median: 0.1 },
      frequency: { value: 2.0, percentile: 40, peer_median: 1.5 },
      trajectory: { value: 0, percentile: 50, peer_median: 0 },
    },
  });
}

function render(args: { stateCode: string; beds: number | null; severityMeasured: boolean }): string {
  const profile = {
    facility: { care_category: "alf_general", beds: args.beds, state_code: args.stateCode },
    state: { code: args.stateCode, name: "Test State", slug: "test-state" },
    cfg: { agencyLong: "Test Agency", agencyShort: "TA", inspectionWindowMonths: 36 },
    inspections: [],
    totals: { inspections: 3 },
    hiddenOlderCount: 0,
    gateInspections: [],
    snapshot: snapshot(args.severityMeasured),
  } as unknown as FacilityProfile;
  return renderToStaticMarkup(createElement(FacilityPeerRank, { profile }));
}

// Control: severity recorded and beds known. The comparison stays.
const supported = render({ stateCode: "CA", beds: 40, severityMeasured: true });
assert.match(supported, SEVERITY_CAPTION, "control: a supported severity figure must still render");
assert.match(supported, /1\.80/, "control: the home's severity value must still render");

// Oregon-style: the peer group has no severity coding.
const noSeverity = render({ stateCode: "OR", beds: 40, severityMeasured: false });
assert.doesNotMatch(
  noSeverity,
  SEVERITY_CAPTION,
  "no severity recorded: the page must not print a weighted-citations-per-bed figure",
);
assert.doesNotMatch(noSeverity, /1\.80/, "no severity recorded: the severity value must not print");
assert.match(
  noSeverity,
  /deficiencies per inspection/i,
  "no severity recorded: the figures that do not need severity can still render",
);

// Illinois-style: severity coded, bed count unknown.
const noBeds = render({ stateCode: "IL", beds: null, severityMeasured: true });
assert.doesNotMatch(
  noBeds,
  SEVERITY_CAPTION,
  "no bed count: the page must not print a per-bed figure (the snapshot divides by 1)",
);
assert.doesNotMatch(noBeds, /1\.80/, "no bed count: the per-bed value must not print");

console.log("comparison guard checks passed");
