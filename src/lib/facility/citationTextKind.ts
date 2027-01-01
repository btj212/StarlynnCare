/**
 * What kind of text a citation row shows, so we never call our own words the
 * state's (2026-12-16 audit).
 *
 *   inspector: the state's own finding text, copied. Labeled verbatim.
 *   rule:      the text of the rule cited, not the finding (MO, CO, IL FOIA,
 *              and CMS F-tag titles in every state).
 *   summary:   StarlynnCare's summary of a state PDF (Washington DSHS and
 *              Pennsylvania DHS rows, read by wa_pdf_parse.py and
 *              pa_pdf_parse.py, which ask the model for a 1-3 sentence
 *              plain-language description). Pennsylvania stores that summary in
 *              inspector_narrative too, so the state is checked before the column.
 *   plain-rule: the rule cited, in StarlynnCare's words (Texas). HHSC's file
 *              gives a rule number and no text.
 */
import { onlineState } from "@/lib/states/online";

export type CitationTextKind = "inspector" | "rule" | "summary" | "plain-rule";

const CMS_FTAG = /^F\d{3,4}$/i;

export function citationTextKind(input: {
  stateCode: string | null | undefined;
  code: string | null | undefined;
  inspectorNarrative: string | null | undefined;
  ruleOnlyState: boolean;
}): CitationTextKind {
  const state = (input.stateCode ?? "").toUpperCase();
  const code = (input.code ?? "").trim();
  const cmsTag = CMS_FTAG.test(code);
  if (state === "PA" && !cmsTag) return "summary";
  // "MDH substantiated maltreatment or licensing violation finding" is our sentence.
  if (code === "MN-SUBST") return "summary";
  if ((input.inspectorNarrative ?? "").trim()) return "inspector";
  if (cmsTag) return "rule";
  if (state === "TX") return "plain-rule";
  if (input.ruleOnlyState) return "rule";
  // No finding on the row: what is left is the rule, and it is not called a finding.
  if (onlineState(state)) return "rule";
  if (state === "WA") return "summary";
  return "inspector";
}

const PDF_ONLY = /^\s*(?:\u2014:\s*)?WA DSHS report:|^\s*https?:\/\//i;

/** Washington: the row points at a state PDF and holds no finding of its own. */
export function isPdfPointer(row: { description: string | null; inspector_narrative: string | null }): boolean {
  return PDF_ONLY.test(row.inspector_narrative ?? "") || PDF_ONLY.test(row.description ?? "");
}

export const CITATION_TEXT_LABEL: Record<CitationTextKind, string> = {
  inspector: "Verbatim citation text",
  rule: "Regulation cited",
  summary: "Summary of the citation, from the state report",
  "plain-rule": "Rule cited, in plain words",
};

export const CITATION_TEXT_NOTE: Record<CitationTextKind, string | null> = {
  inspector: null,
  rule: "This is the rule that was cited, not the inspector's specific finding.",
  summary:
    "StarlynnCare wrote this summary from the state's PDF report. Open the report for the exact wording.",
  "plain-rule": "This is our wording of the rule that was cited. HHSC's file does not say what the inspector found.",
};

/**
 * Washington's stored "Type A/B/C" came from our PDF reader. DSHS ranks
 * violations as minimal, moderate, serious or imminent danger (ALF Enforcement
 * Action Options), so we do not print Type A as the state's level.
 */
export function levelIsOurs(stateCode: string, code: string | null | undefined): boolean {
  return stateCode === "WA" && !CMS_FTAG.test((code ?? "").trim());
}

/** False for our own row ids ("__wa_c4d4", "MN-SUBST") stored where a rule number goes. */
export function isRuleCode(code: string | null | undefined): code is string {
  const text = (code ?? "").trim();
  return text !== "" && text !== "MN-SUBST" && !text.startsWith("__") && !/^[0-9a-f]{16}$/i.test(text);
}

/**
 * A state's rule prefix in front of a stored code, once. Washington rows can
 * already hold "WAC 388-78A-2100", which rendered as "WAC §WAC 388-78A-2100".
 */
export function prefixedRuleCode(prefix: string, code: string): string {
  const trimmed = code.trim();
  // Texas files cite a tag number. The section it stands for is in the rule text.
  if (/^P-\d{4}$/.test(trimmed)) return `Tag ${trimmed}`;
  const lead = prefix.replace(/[§\s]+$/u, "").trim();
  if (lead && trimmed.toUpperCase().startsWith(`${lead.toUpperCase()} `)) return trimmed;
  // "F" + "F0689" printed "FF0689", and "A.A.C. § R" + "R9-10-806" printed "RR9-10-806".
  if (/[A-Z]$/.test(prefix) && trimmed.startsWith(prefix.slice(-1))) return `${prefix.slice(0, -1)}${trimmed}`;
  return `${prefix}${trimmed}`;
}
