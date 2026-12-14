import {
  OR_COUNTS_WITHHELD_LONG,
  isCountableCitationFor,
  isOregon,
} from "@/lib/facility/orHold";
import { topTierLabel } from "@/lib/states/severityScale";

/**
 * Every public citation count names its window and source.
 * Profile sections show the free-tier display window (3 years).
 * Hub lists and city A–Z counts use every year in the ingested state file.
 */

export const PROFILE_CITATION_WINDOW_YEARS = 3;

/** Newest visits rendered on a profile. Older window visits stay on /inspections. */
export const PROFILE_VISIBLE_VISITS = 25;

export function profileCitationWindowPhrase(agencyShort: string): string {
  return `in the last ${PROFILE_CITATION_WINDOW_YEARS} years (${agencyShort})`;
}

export function allYearsCitationWindowPhrase(agencyShort: string): string {
  return `all years on file (${agencyShort})`;
}

export function citationCountPhrase(opts: {
  count: number;
  agencyShort: string;
  window: "profile" | "all-years";
  kind?: "citation" | "serious";
  stateCode?: string | null;
}): string {
  if (isOregon(opts.stateCode)) return OR_COUNTS_WITHHELD_LONG;
  const kind = opts.kind ?? "citation";
  const noun =
    opts.count === 1
      ? kind === "serious"
        ? "serious citation"
        : "citation"
      : kind === "serious"
        ? "serious citations"
        : "citations";
  const window =
    opts.window === "profile"
      ? profileCitationWindowPhrase(opts.agencyShort)
      : allYearsCitationWindowPhrase(opts.agencyShort);
  if (opts.count === 0) {
    return opts.window === "profile"
      ? `no ${kind === "serious" ? "serious citations" : "citations"} ${window}`
      : `no ${kind === "serious" ? "serious citations" : "citations"} on file, ${window}`;
  }
  const n = opts.count === 1 && kind === "citation" ? "one" : String(opts.count);
  return `${n} ${noun} ${window}`;
}

/** ISO day `years` before `today`. Uses the UTC calendar so tests do not drift. */
export function profileWindowStart(
  today: string,
  years = PROFILE_CITATION_WINDOW_YEARS,
): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(today);
  if (!match) return today.slice(0, 10);
  const dt = new Date(Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3])));
  dt.setUTCFullYear(dt.getUTCFullYear() - years);
  return dt.toISOString().slice(0, 10);
}

export function inspectionInProfileWindow(inspectionDate: string, today: string): boolean {
  const day = inspectionDate.slice(0, 10);
  const todayDay = today.slice(0, 10);
  return day >= profileWindowStart(todayDay) && day <= todayDay;
}

/**
 * California always names the three-year window, including when every stored
 * visit is already inside it. Other states keep the older-rows check.
 */
export function countsCoverProfileWindow(stateCode: string, hiddenOlderCount: number): boolean {
  if (stateCode.toUpperCase() === "CA") return true;
  return hiddenOlderCount > 0;
}

/** One class after "Of these, ". Zero is "none are", not "0 are". */
function classCountPhrase(count: number, label: string): string {
  if (count === 0) return `none are ${label}`;
  if (count === 1) return `1 is ${label}`;
  return `${count} are ${label}`;
}

/**
 * California class split for the citations already counted in the window.
 * The sentence always starts "Of these, ".
 * One uses "is". Two or more use "are". Zero uses "none are",
 * which names the class and does not call the record clean.
 * A zero total stays blank: there is no set to split.
 * A zero "other" count stays off the sentence, as it did before.
 */
export function caTypeDistributionSentence(typeA: number, typeB: number, other: number): string {
  if (typeA + typeB + other === 0) return "";
  const parts = [classCountPhrase(typeA, "Type A"), classCountPhrase(typeB, "Type B")];
  if (other > 0) parts.push(classCountPhrase(other, "other"));
  const [first, ...rest] = parts;
  const body =
    rest.length === 1
      ? `${first} and ${rest[0]}`
      : `${first}, ${rest.slice(0, -1).join(", ")}, and ${rest[rest.length - 1]}`;
  return `Of these, ${body}.`;
}

export type CitationInspectionInput = {
  id: string;
  inspection_date: string;
  is_complaint?: boolean;
  raw_data?: { outcome?: string | null } | null;
};

export type CitationDeficiencyInput = {
  inspection_id: string;
  class?: string | null;
  /** Accepted and ignored. A null code must not change the count. */
  code?: string | null;
};

export type CitationWindowSummary = {
  inspections: number;
  citations: number;
  typeA: number;
  typeB: number;
  other: number;
  substantiatedWithoutRows: number;
};

/**
 * Headline counts for the profile window.
 * California counts deficiency rows only. A substantiated complaint with no
 * rows stays on that visit and is not added here.
 * Every other state keeps the previous total: rows plus those gaps.
 */
export function summarizeCitationWindow(args: {
  inspections: CitationInspectionInput[];
  deficiencies: CitationDeficiencyInput[];
  stateCode: string;
  today: string;
}): CitationWindowSummary {
  const inWindow = args.inspections.filter((row) =>
    inspectionInProfileWindow(row.inspection_date, args.today),
  );
  const ids = new Set(inWindow.map((row) => row.id));
  // A header or comment-only code is not a citation. A null code still is,
  // except an Oregon null-code row, which was attached to the wrong visit.
  const defs = args.deficiencies.filter(
    (row) => ids.has(row.inspection_id) && isCountableCitationFor(args.stateCode, row.code),
  );
  const typeA = defs.filter((row) => row.class === "Type A").length;
  const typeB = defs.filter((row) => row.class === "Type B").length;
  const other = defs.length - typeA - typeB;
  const rowsByInspection = new Map<string, number>();
  for (const row of defs) {
    rowsByInspection.set(row.inspection_id, (rowsByInspection.get(row.inspection_id) ?? 0) + 1);
  }
  const substantiatedWithoutRows = inWindow.filter(
    (row) =>
      row.is_complaint === true &&
      row.raw_data?.outcome === "Substantiated" &&
      (rowsByInspection.get(row.id) ?? 0) === 0,
  ).length;
  const citations =
    args.stateCode.toUpperCase() === "CA"
      ? typeA + typeB + other
      : defs.length + substantiatedWithoutRows;
  const inspections =
    args.stateCode.toUpperCase() === "WA"
      ? inWindow.filter((row) => !row.is_complaint).length
      : inWindow.length;
  return {
    inspections,
    citations,
    typeA,
    typeB,
    other,
    substantiatedWithoutRows,
  };
}

/**
 * The same summary as `summarizeCitationWindow`, from exact counts.
 * The profile page does not load every visit, so the headline must not
 * be `inspections.length` of the newest 25 rows.
 * Washington inspections are the window rows that are not complaints.
 * California citations are deficiency rows only.
 */
export type CitationWindowCountInput = {
  /** Inspections in the profile window, complaints included. */
  windowInspections: number;
  /** Of those, rows stored with is_complaint true. */
  windowComplaints: number;
  /**
   * Countable deficiency rows whose parent visit is in the window.
   * The caller applies isCountableCitation. A header row is not included.
   */
  windowDeficiencies: number;
  windowTypeA: number;
  windowTypeB: number;
  /**
   * Window complaint visits marked Substantiated that have no countable
   * deficiency row. isCountableCitation decides "has a row".
   */
  substantiatedWithoutRows: number;
};

export function citationSummaryFromCounts(
  counts: CitationWindowCountInput,
  stateCode: string,
): CitationWindowSummary {
  const typeA = counts.windowTypeA;
  const typeB = counts.windowTypeB;
  const other = counts.windowDeficiencies - typeA - typeB;
  const code = stateCode.toUpperCase();
  const citations =
    code === "CA"
      ? typeA + typeB + other
      : counts.windowDeficiencies + counts.substantiatedWithoutRows;
  const inspections =
    code === "WA" ? counts.windowInspections - counts.windowComplaints : counts.windowInspections;
  return {
    inspections,
    citations,
    typeA,
    typeB,
    other,
    substantiatedWithoutRows: counts.substantiatedWithoutRows,
  };
}

type SevereCandidate = {
  class?: string | null;
  code?: string | null;
  immediate_jeopardy?: boolean | null;
  severity?: number | null;
  state_severity_raw?: string | null;
  scope_severity_code?: string | null;
};

/** Top tier of the state's own scale. California stays Type A only. */
export function isProfileSevereFinding(
  d: SevereCandidate,
  stateCode: string,
  scope?: "cms" | "cdphe" | null,
): boolean {
  if (stateCode.toUpperCase() === "CA") return d.class === "Type A";
  return topTierLabel(stateCode, d, scope) != null;
}

function daysBefore(today: string, days: number): string {
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(today);
  if (!match) return today.slice(0, 10);
  const dt = new Date(Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3])));
  dt.setUTCDate(dt.getUTCDate() - days);
  return dt.toISOString().slice(0, 10);
}

/**
 * Newest severe finding inside 90 days. `inspections` must be newest-first;
 * the walk stops at the first visit older than the cutoff.
 */
export function selectMostRecentSevereFinding<
  TDef extends SevereCandidate,
  TInsp extends { id: string; inspection_date: string },
>(args: {
  stateCode: string;
  scope?: "cms" | "cdphe" | null;
  inspections: TInsp[];
  deficienciesByInspection: Map<string, TDef[]>;
  today: string;
}): { date: string; deficiency: TDef } | null {
  const cutoff = daysBefore(args.today.slice(0, 10), 90);
  for (const insp of args.inspections) {
    if (insp.inspection_date.slice(0, 10) < cutoff) break;
    const defs = args.deficienciesByInspection.get(insp.id) ?? [];
    const severe = defs.find((d) => isProfileSevereFinding(d, args.stateCode, args.scope));
    if (severe) return { date: insp.inspection_date, deficiency: severe };
  }
  return null;
}
