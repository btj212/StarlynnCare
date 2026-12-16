/**
 * What kind of text a citation row shows, so we never call our own words the
 * state's (2026-12-16 audit).
 *
 *   inspector: the state's own finding text, copied. Labeled verbatim.
 *   rule:      the text of the rule cited, not the finding (MO, CO, IL FOIA,
 *              and CMS F-tag titles in every state).
 *   summary:   StarlynnCare's summary of a state PDF (Washington DSHS rows read
 *              by wa_pdf_parse.py, which asks the model for a 1-3 sentence
 *              plain-language description).
 */
export type CitationTextKind = "inspector" | "rule" | "summary";

const CMS_FTAG = /^F\d{3,4}$/i;

export function citationTextKind(input: {
  stateCode: string | null | undefined;
  code: string | null | undefined;
  inspectorNarrative: string | null | undefined;
  ruleOnlyState: boolean;
}): CitationTextKind {
  if ((input.inspectorNarrative ?? "").trim()) return "inspector";
  if (CMS_FTAG.test((input.code ?? "").trim())) return "rule";
  if (input.ruleOnlyState) return "rule";
  if ((input.stateCode ?? "").toUpperCase() === "WA") return "summary";
  return "inspector";
}

export const CITATION_TEXT_LABEL: Record<CitationTextKind, string> = {
  inspector: "Verbatim citation text",
  rule: "Regulation cited",
  summary: "Summary of the citation, from the state report",
};

export const CITATION_TEXT_NOTE: Record<CitationTextKind, string | null> = {
  inspector: null,
  rule: "This is the rule that was cited, not the inspector's specific finding.",
  summary:
    "StarlynnCare wrote this summary from the state's PDF report. Open the report for the exact wording.",
};

/**
 * A state's rule prefix in front of a stored code, once. Washington rows can
 * already hold "WAC 388-78A-2100", which rendered as "WAC §WAC 388-78A-2100".
 */
export function prefixedRuleCode(prefix: string, code: string): string {
  const trimmed = code.trim();
  const lead = prefix.replace(/[§\s]+$/u, "").trim();
  if (lead && trimmed.toUpperCase().startsWith(`${lead.toUpperCase()} `)) return trimmed;
  return `${prefix}${trimmed}`;
}
