import {
  COUNTABLE_CITATION_OR_FILTER,
  isCountableCitation,
} from "@/lib/facility/countableCitation";

/**
 * Oregon display hold. The old attached deficiency rows (code is null)
 * stay in the database until a later, separate delete. While this module's
 * switches are in their shipping state, Oregon pages do not count those
 * rows, do not read a missing count as a clean record, and do not print
 * peer-comparison numbers.
 *
 * `isCountableCitation` is unchanged. It has no state argument, and a null
 * code still counts for every other state.
 */

/** Accepts a state code or a slug, any case, trimmed. */
export function isOregon(state: string | null | undefined): boolean {
  const key = state?.trim().toLowerCase();
  return key === "or" || key === "oregon";
}

/**
 * While false, every Oregon home withholds citation claims. Blake flips
 * this in a later PR after the new tables are verified. Not an env var.
 */
export const OR_CITATION_CLAIMS_ENABLED = false as const;

/** Hide severity, repeats, frequency, and trajectory for every Oregon home. */
export const OR_PEER_COMPARISON_HIDDEN = true as const;

export const OR_COUNTS_WITHHELD_SHORT = "Citation counts for Oregon homes are not shown yet.";

/** Inspections page while the report text is not loaded. */
export const OR_INSPECTIONS_PAGE_SUMMARY =
  "These are the inspections of this home that we have on file. The text of the state's reports is not shown yet.";

export function orInspectionsMetaDescription(name: string, city: string, stateName: string): string {
  return `${name} in ${city}, ${stateName}. ${OR_INSPECTIONS_PAGE_SUMMARY}`;
}

export const OR_CITY_INDEX_DECK = "Each link opens that home's inspection record.";

export const OR_COUNTS_WITHHELD_LONG =
  "Citation counts and the text of findings for Oregon homes are not shown yet while the state's violation records are loaded. Each visit lists the number the state recorded for it where there is one; the text is not loaded.";

export const OR_NEUTRAL_LINE_PREFIX = "This ";

export const OR_NEUTRAL_PUBLIC_FILE =
  "is in the Oregon Department of Human Services public file.";

export const OR_NEUTRAL_SUMMARY_FOUND =
  "The stored text does not include what the inspector found.";

export const OR_NEUTRAL_SUMMARY_NO_REPORT =
  "The stored record does not include a written report for this visit.";

/** PostgREST `or` filter: Oregon null-code rows are not citations. */
export const OR_COUNTABLE_CITATION_OR_FILTER =
  "and(code.not.is.null,code.neq.C0010,code.neq.M9999,code.not.match.^[A-Z]0000$)";

// The visit word may include an apostrophe. It is built here so the pattern
// stays one expression and the character class does not open a string.
const NEUTRAL_VISIT = "[a-z" + String.fromCharCode(39) + " -]+";
const NEUTRAL_SUMMARY_RE = new RegExp(
  "^This " +
    NEUTRAL_VISIT +
    " is in the Oregon Department of Human Services public file\\. (The stored text does not include what the inspector found|The stored record does not include a written report for this visit)\\.$",
);

/**
 * Phrases an Oregon page must not print while claims are withheld.
 * Used by tests. The section 4 strings themselves match none of these.
 */
export const OR_BANNED_PHRASES: readonly RegExp[] = [
  /\bno\s+(citations?|violations?|deficienc(y|ies)|findings?|issues|complaints|problems)\b/i,
  /\b(0|zero)\s+(citations?|violations?|deficienc(y|ies)|findings?)\b/i,
  /\bclean\b/i,
  /nothing\s+(on record|reported|found|to report)/i,
  /in the last 3 years\s*\(ODHS\)/i,
  /on file \(all years\)/i,
  /\bwithout (any )?(citations?|violations?)\b/i,
  /\bno record of\b/i,
  /HHSC/i,
  /has not published/i,
];

export function orVisitStoredCountLine(n: number | null | undefined): string {
  if (typeof n === "number" && Number.isFinite(n) && n > 0) {
    const whole = Math.trunc(n);
    return `The state recorded ${whole} deficienc${whole === 1 ? "y" : "ies"} for this visit. The text is not loaded.`;
  }
  return "Text for this visit is not loaded.";
}

export const OR_VIOLATIONS_HEADING = "Oregon violation reports";
export const OR_ACTIONS_HEADING = "Oregon regulatory actions";
export const OR_PORTAL_END_DATE_LABEL = "End date on the portal";
export const OR_REPORT_TEXT_NOT_LOADED = "Text for this report is not loaded.";

const OR_OAR_RE = /\bOAR\b/;
const OR_TAG_RE = /\b[VCMFAEZ]\d{4}\b/;
const OR_CHAPTER_RE = /\b(?:411|333|309)-\d{3}-\d{4}/;

/** True when stored visit text contains an Oregon rule code or tag. */
export function orTextHasRuleCode(text: string | null | undefined): boolean {
  if (!text) return false;
  return OR_OAR_RE.test(text) || OR_TAG_RE.test(text) || OR_CHAPTER_RE.test(text);
}
export const OR_LATER_REPORTS_NOTE = "Later reports may not be included.";

export function orReportCountLabel(n: number, noun: "violation report" | "regulatory action"): string {
  return `${n} ${noun}${n === 1 ? "" : "s"}`;
}

/** The load-date sentence, without the note that the list may be incomplete. */
export function oregonViolationsLoadedDate(date: string): string {
  return `From the Oregon violation records, loaded ${date}.`;
}

/** Long date already formatted in America/Los_Angeles. */
export function OR_VIOLATIONS_LOADED_LABEL(date: string): string {
  return `${oregonViolationsLoadedDate(date)} ${OR_LATER_REPORTS_NOTE}`;
}

export function formatOregonLoadedDate(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat("en-US", {
    dateStyle: "long",
    timeZone: "America/Los_Angeles",
  }).format(date);
}

export function newestOregonLoadedAt(dates: Array<string | null | undefined>): string | null {
  let newest: string | null = null;
  let newestMs = Number.NEGATIVE_INFINITY;
  for (const iso of dates) {
    if (!iso) continue;
    const ms = new Date(iso).getTime();
    if (Number.isNaN(ms) || ms < newestMs) continue;
    newestMs = ms;
    newest = iso;
  }
  return newest;
}

/**
 * True for the two template lines that replace a stored inspection summary.
 * A real model-written sentence does not match.
 */
export function isNeutralNoTextSummary(s: string | null | undefined): boolean {
  if (!s) return false;
  return NEUTRAL_SUMMARY_RE.test(s.trim());
}

/** Old attached Oregon rows: the code is missing. Other states are never hidden here. */
export function isHiddenOrAttachedRow(
  state: string | null | undefined,
  code: string | null | undefined,
): boolean {
  if (!isOregon(state)) return false;
  return code == null || code.trim() === "";
}

export function isCountableCitationFor(
  state: string | null | undefined,
  code: string | null | undefined,
): boolean {
  return !isHiddenOrAttachedRow(state, code) && isCountableCitation(code);
}

export function countableCitationOrFilterFor(state: string | null | undefined): string {
  return isOregon(state) ? OR_COUNTABLE_CITATION_OR_FILTER : COUNTABLE_CITATION_OR_FILTER;
}

export type OrWithholdInput = {
  state: string | null | undefined;
  storedDeficiencyCount?: number | null;
  shownCitationRows?: number;
  hiddenAttachedRows?: number;
  violationRows?: number;
  actionRows?: number;
};

/**
 * Whether this home must not print a citation count, a zero, or a clean
 * record. Not Oregon: always false. Oregon with the switch off: always
 * true. The optional `claimsEnabled` argument lets a test simulate the
 * future switch without mutating the constant.
 */
export function orHomeWithholdsCitationClaims(
  input: OrWithholdInput,
  claimsEnabled: boolean = OR_CITATION_CLAIMS_ENABLED,
): boolean {
  if (!isOregon(input.state)) return false;
  if (!claimsEnabled) return true;

  const { storedDeficiencyCount, shownCitationRows, hiddenAttachedRows, violationRows, actionRows } =
    input;
  if (
    storedDeficiencyCount === undefined ||
    shownCitationRows === undefined ||
    hiddenAttachedRows === undefined ||
    violationRows === undefined ||
    actionRows === undefined
  ) {
    return true;
  }
  if (hiddenAttachedRows > 0) return true;
  if (storedDeficiencyCount == null) return true;
  if (storedDeficiencyCount > shownCitationRows) return true;
  if (violationRows + actionRows > 0) return true;
  return false;
}

/** A printed count. Oregon returns the short withheld line instead of the number. */
export function orDisplayedCount(state: string | null | undefined, formatted: string): string {
  return orHomeWithholdsCitationClaims({ state }) ? OR_COUNTS_WITHHELD_SHORT : formatted;
}

/** Chips, the record sort, and the all-years footnote. Oregon uses orHold, not the Texas helper. */
export function orCitationCountsHidden(state: string | null | undefined): boolean {
  return orHomeWithholdsCitationClaims({ state });
}

/**
 * Listing still uses every raw row. The displayed 1/0 flag drops an Oregon
 * home whose only rows are the old attached null-code rows.
 */
export function cityCountSignals(
  stateCode: string,
  rows: Array<{ facilityId: string; code: string | null | undefined }>,
): { anyDef: Set<string>; displayedDef: Set<string> } {
  const anyDef = new Set<string>();
  const displayedDef = new Set<string>();
  for (const row of rows) {
    anyDef.add(row.facilityId);
    if (!isHiddenOrAttachedRow(stateCode, row.code)) displayedDef.add(row.facilityId);
  }
  return { anyDef, displayedDef };
}

type CitationGlance = {
  withCitation?: number;
  withCitationPct?: number;
  citationsLast12?: number;
  citationsLast36?: number;
  topCitedLast12Count?: number;
  topCitedLast12Name?: string | null;
  seriousLast12?: number;
  homesWithSeriousLast12?: number;
};

/**
 * Copy helpers keep their existing sentences when called the way the locked
 * tests call them. The page passes this glance so an Oregon city does not
 * print a citation count while claims are withheld.
 */
export function withholdOregonCitationGlance<T extends CitationGlance>(
  state: string | null | undefined,
  glance: T,
): T {
  if (!orHomeWithholdsCitationClaims({ state })) return glance;
  return {
    ...glance,
    withCitation: 0,
    withCitationPct: 0,
    citationsLast12: 0,
    citationsLast36: 0,
    topCitedLast12Count: 0,
    topCitedLast12Name: null,
    seriousLast12: 0,
    homesWithSeriousLast12: 0,
  };
}

/** Drop stat cells whose label is a citation claim. Other states pass through. */
export function omitOregonCitationStatItems<T extends { label: string }>(
  state: string | null | undefined,
  items: T[],
): T[] {
  if (!orHomeWithholdsCitationClaims({ state })) return items;
  return items.filter((item) => !/citation/i.test(item.label));
}

/** Drop the "how many have a citation on file" question on an Oregon city page. */
export function omitOregonCitationFaqs<T extends { q: string }>(
  state: string | null | undefined,
  pairs: T[],
): T[] {
  if (!orHomeWithholdsCitationClaims({ state })) return pairs;
  return pairs.filter((pair) => !/citation/i.test(pair.q));
}
