import { normalizeSections } from "@/lib/wa-review/decide";
import type { AgentPrefill, CitedKind, InspectionType, LoaderGuess } from "@/lib/wa-review/types";

/**
 * Drafts follow the facts-only sentences Blake asked for, in the tone of
 * scrapers/summarize_inspections.py (SYSTEM_PROMPT_WA): two or three plain
 * sentences, the visit kind named, and what was found stated without an
 * evaluative adjective. There is no WAC title map in this repo.
 * scrapers/plain_visit_summaries.py titles 77 Ill. Adm. Code, not these codes,
 * so the draft lists the section ids only.
 */

const MONTHS = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];

export function formatReviewDate(iso: string): string {
  const [year, month, day] = iso.split("-").map((part) => Number(part));
  const name = MONTHS[month - 1];
  if (!name || !year || !day) return iso;
  return `${name} ${day}, ${year}`;
}

function kindLabel(kind: CitedKind | InspectionType): string {
  if (kind === "follow_up") return "follow-up";
  return kind;
}

function describedVisit(kind: CitedKind | InspectionType, date: string, sections: readonly string[]): string {
  const when = formatReviewDate(date);
  const listed = normalizeSections(sections);
  if (kind === "full" && listed.length === 0) {
    return `DSHS completed a full inspection on ${when} and reported no deficiencies.`;
  }
  const label = kindLabel(kind);
  if (listed.length === 0) {
    return `DSHS completed a ${label} inspection on ${when}.`;
  }
  const noun = listed.length === 1 ? "requirement" : "requirements";
  return `DSHS completed a ${label} inspection on ${when}. The state cited ${listed.length} ${noun}: ${listed.join(", ")}.`;
}

function backInCompliance(date: string | null): string {
  if (!date) return "DSHS found the home back in compliance.";
  return `DSHS found the home back in compliance as of ${formatReviewDate(date)}.`;
}

/**
 * A prefill wins. The loader guess is used only when there is no prefill.
 * A reading with no date stays blank rather than inventing a visit.
 */
export function draftSummary(
  prefill: AgentPrefill | null,
  loader: LoaderGuess | null,
): string {
  if (
    prefill &&
    prefill.letter_kind === "follow_up" &&
    prefill.cited_report_date &&
    prefill.cited_report_kind
  ) {
    const visit = describedVisit(
      prefill.cited_report_kind,
      prefill.cited_report_date,
      prefill.cited_report_sections,
    );
    return `${visit} ${backInCompliance(prefill.back_in_compliance_date)}`;
  }
  if (prefill && prefill.letter_kind === "consultation" && prefill.this_letter_date) {
    return `DSHS completed a full inspection on ${formatReviewDate(prefill.this_letter_date)}. The letter describes a consultation and lists no cited requirements.`;
  }
  if (prefill && prefill.letter_kind === "full" && prefill.this_letter_date) {
    return describedVisit("full", prefill.this_letter_date, prefill.cited_report_sections);
  }
  if (prefill) return "";
  if (loader?.visit_date && loader.inspection_type === "consultation") {
    return `DSHS completed a full inspection on ${formatReviewDate(loader.visit_date)}. The letter describes a consultation and lists no cited requirements.`;
  }
  if (loader?.visit_date && loader.inspection_type) {
    return describedVisit(loader.inspection_type, loader.visit_date, loader.sections);
  }
  return "";
}
