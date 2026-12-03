import { findBannedPhrases } from "@/lib/wa-review/bannedPhrases";
import {
  isComplaintKind,
  isInspectionType,
  type AgentPrefill,
  type FormStart,
  type InspectionType,
  type LoaderGuess,
  type ReviewStatus,
  type StoredVisit,
} from "@/lib/wa-review/types";

const DATE = /^\d{4}-\d{2}-\d{2}$/;

export function normalizeSections(raw: readonly string[]): string[] {
  const seen = new Set<string>();
  const out: string[] = [];
  for (const item of raw) {
    const code = item.trim();
    if (!code || seen.has(code)) continue;
    seen.add(code);
    out.push(code);
  }
  out.sort();
  return out;
}

export function parseSectionField(value: string): string[] {
  return normalizeSections(value.split(/[\s,]+/));
}

/**
 * The form opens on the agent prefill when one exists. Otherwise it opens
 * on the loader guess. The reviewer can change every field.
 */
export function formStart(
  prefill: AgentPrefill | null,
  loader: LoaderGuess | null,
): FormStart {
  if (
    prefill &&
    prefill.letter_kind === "follow_up" &&
    prefill.cited_report_date &&
    prefill.cited_report_kind
  ) {
    return {
      inspection_date: prefill.cited_report_date,
      inspection_type: prefill.cited_report_kind,
      sections: normalizeSections(prefill.cited_report_sections),
      source: "prefill",
    };
  }
  if (
    prefill &&
    prefill.this_letter_date &&
    (prefill.letter_kind === "full" || prefill.letter_kind === "consultation")
  ) {
    const kind: InspectionType =
      prefill.letter_kind === "consultation" ? "consultation" : "full";
    return {
      inspection_date: prefill.this_letter_date,
      inspection_type: kind,
      sections:
        kind === "consultation"
          ? []
          : normalizeSections(prefill.cited_report_sections),
      source: "prefill",
    };
  }
  if (prefill) {
    return {
      inspection_date: "",
      inspection_type: "",
      sections: [],
      source: "prefill",
    };
  }
  return {
    inspection_date: loader?.visit_date ?? "",
    inspection_type: loader?.inspection_type ?? "",
    sections: normalizeSections(loader?.sections ?? []),
    source: "loader",
  };
}

export type DecisionInput = {
  action: "approve" | "skip" | "needs_second_look" | "reopen";
  currentStatus?: ReviewStatus;
  sourceMissing: boolean;
  inspectionDate: string;
  inspectionType: string;
  sections: readonly string[];
  summary: string;
  reviewer: string;
  note: string;
  facilityName?: string | null;
};

export type Decision =
  | { ok: true; status: "skipped" | "needs_second_look" | "pending" }
  | { ok: true; status: "approved"; visit: StoredVisit }
  | { ok: false; error: string };

function bannedWording(input: DecisionInput): string | null {
  const summaryHits = findBannedPhrases(input.summary ?? "", input.facilityName);
  const noteHits = findBannedPhrases(input.note ?? "", input.facilityName);
  const hits = [...new Set([...summaryHits, ...noteHits])];
  if (hits.length === 0) return null;
  const where = [
    summaryHits.length > 0 ? "summary" : "",
    noteHits.length > 0 ? "note" : "",
  ].filter(Boolean).join(" and ");
  return `The ${where} uses wording this review refuses: ${hits.join(", ")}.`;
}

/**
 * Approve stores one visit: the cited report. A follow-up letter is not a
 * second visit. is_complaint follows the kind. A missing PDF can only be skipped.
 * A row marked needs_second_look cannot be approved until that status changes.
 */
export function decide(input: DecisionInput): Decision {
  if (input.action === "skip") {
    const banned = bannedWording(input);
    if (banned) return { ok: false, error: banned };
    return { ok: true, status: "skipped" };
  }
  if (input.action === "needs_second_look") {
    if (input.sourceMissing) {
      return { ok: false, error: "Source file missing at DSHS" };
    }
    const banned = bannedWording(input);
    if (banned) return { ok: false, error: banned };
    return { ok: true, status: "needs_second_look" };
  }
  if (input.action === "reopen") {
    return { ok: true, status: "pending" };
  }
  if (input.sourceMissing) {
    return { ok: false, error: "Source file missing at DSHS" };
  }
  if (input.currentStatus === "needs_second_look") {
    return {
      ok: false,
      error: "This row needs a second look. Change that status before approving.",
    };
  }
  const banned = bannedWording(input);
  if (banned) return { ok: false, error: banned };
  if (!isInspectionType(input.inspectionType)) {
    return { ok: false, error: "Choose the report kind. Complaint is allowed." };
  }
  if (!DATE.test(input.inspectionDate)) {
    return { ok: false, error: "The cited report needs a date." };
  }
  if (!(input.summary ?? "").trim()) {
    return { ok: false, error: "Write a summary before approving." };
  }
  if (!(input.reviewer ?? "").trim()) {
    return { ok: false, error: "Enter the reviewer name before approving." };
  }
  const sections = normalizeSections(input.sections);
  return {
    ok: true,
    status: "approved",
    visit: {
      inspection_date: input.inspectionDate,
      inspection_type: input.inspectionType,
      cited_sections: sections,
      citation_count: sections.length,
      is_complaint: isComplaintKind(input.inspectionType),
    },
  };
}

/**
 * Visits an approval of this prefill would store. Always zero or one.
 * The follow-up letter's own date is never a second visit.
 */
export function visitsFromPrefill(
  prefill: AgentPrefill,
  sourceMissing: boolean,
): StoredVisit[] {
  if (sourceMissing) return [];
  const start = formStart(prefill, null);
  const decision = decide({
    action: "approve",
    sourceMissing,
    inspectionDate: start.inspection_date,
    inspectionType: start.inspection_type,
    sections: start.sections,
    summary: "Draft summary for the visit mapping.",
    reviewer: "Reviewer",
    note: "",
  });
  if (!decision.ok || decision.status !== "approved") return [];
  return [decision.visit];
}
