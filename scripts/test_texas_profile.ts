/**
 * Why these checks exist:
 * The Texas file gives a rule and a letter, not what the inspector wrote. A
 * page must say that, must not print our rule wording as a quote, must use the
 * state's own severity words, and must not link to a page that shows nothing.
 *
 * Run: npx tsx scripts/test_texas_profile.ts
 */
import assert from "node:assert/strict";
import { CITATION_TEXT_NOTE, citationTextKind, prefixedRuleCode } from "../src/lib/facility/citationTextKind";
import type { DeficiencyRow, FacilityProfile } from "../src/lib/facility/loadFacilityProfile";
import { stateReportLink } from "../src/lib/facility/stateReportLink";
import { findingLevel } from "../src/lib/facility/recordBrief";
import { worstFinding } from "../src/lib/facility/seriousFindings";
import { visitKindLabel } from "../src/lib/facility/visitLabel";
import { txProfileConfig } from "../src/lib/states/TX/profileConfig";
import type { Deficiency } from "../src/lib/types";

const cited = (letter: string, severity: number | null) =>
  ({
    code: "P-1861",
    class: null,
    severity,
    immediate_jeopardy: severity === 4,
    scope_severity_code: letter,
    state_severity_raw: letter,
    description: "The home must give medication as ordered.",
  }) as unknown as Deficiency;

const tags: Array<[string, number | null, string | null]> = [
  ["A", 1, "Potential for minimal harm"],
  ["E", 2, "Potential for harm"],
  ["G", 3, "Actual harm"],
  ["K", 4, "Immediate threat"],
  ["0", null, null],
];
for (const [letter, severity, label] of tags) {
  const tag = txProfileConfig.formatSeverityTag(cited(letter, severity));
  assert.equal(tag?.label ?? null, label, letter);
  assert.doesNotMatch(tag?.label ?? "", /jeopardy/i);
}
assert.equal(txProfileConfig.deficiencyTextIsRuleOnly, true);
assert.match(txProfileConfig.recordNote ?? "", /does not include what the inspector wrote/);

const level = findingLevel("TX", cited("K", 4) as unknown as DeficiencyRow, txProfileConfig as FacilityProfile["cfg"]);
assert.equal(level?.label, "Severity K");
assert.equal(level?.meaning, "a pattern, immediate threat to health or safety");
assert.equal(level?.rank, 3);

const kind = citationTextKind({ stateCode: "TX", code: "P-1861", inspectorNarrative: null, ruleOnlyState: true });
assert.equal(kind, "plain-rule");
assert.match(CITATION_TEXT_NOTE[kind] ?? "", /does not say what the inspector found/);
assert.equal(prefixedRuleCode("26 TAC §", "P-1861"), "Tag P-1861");
assert.equal(prefixedRuleCode("26 TAC §", "553.265"), "26 TAC §553.265");

assert.equal(stateReportLink("https://tulip.hhs.texas.gov/TULIP/s/ltc-provider-search"), null);

const visit = (inspection_type: string, is_complaint: boolean, full_book_type: string | null, visit_sequence: string | null) =>
  visitKindLabel({ inspection_type, is_complaint, raw_data: { full_book_type, visit_sequence } });
assert.equal(visit("Health Visit", false, "Renewal", "Initial"), "License renewal inspection");
assert.equal(visit("Health Visit", true, null, "Initial"), "Complaint or incident investigation");
assert.equal(visit("Health Visit", true, null, "Follow-up"), "Complaint or incident investigation (follow-up)");
assert.equal(visit("Life Safety Code", false, null, "Initial"), "Building safety inspection");

// A visit's badge names its worst finding, whatever order the rows arrive in.
const mixed = [cited("D", 2), cited("J", 4), cited("G", 3)];
assert.equal(worstFinding("TX", mixed)?.scope_severity_code, "J");
assert.equal(worstFinding("OR", mixed)?.scope_severity_code, "D");

console.log("Texas profile checks passed");
