import { formatInspectionListDate } from "@/lib/format/formatRecordDate";
import { hasAnyInspection } from "@/lib/facility/inspectionPresence";
import { inspectionInProfileWindow } from "@/lib/facility/citationWindow";
import {
  TEXAS_RECENT_RESULTS,
  texasRecentResultsUnpublished,
} from "@/lib/facility/texasRecord";
import { todayIsoDate } from "@/lib/data/inspectionDates";
import {
  OR_COUNTS_WITHHELD_LONG,
  orHomeWithholdsCitationClaims,
} from "@/lib/facility/orHold";

/**
 * Facility-page sentences that name a citation, a license noun, or a peer
 * comparison. Counts are deficiency rows. `inspections.total_deficiency_count`
 * is not a source for these sentences.
 */

export type CitationRecordInput = {
  stateCode?: string | null;
  regulatorAbbr: string;
  /** Deficiency rows whose visit is inside the 3-year window. */
  windowCount: number;
  /** Visits inside that window. Texas uses this so an empty window is not "0 citations". */
  inspectionCount: number;
  /**
   * Deficiency rows we hold, any year, from the bounded inspection list.
   * Omit when the caller only knows the window. `0` means the rows we hold
   * contain no citation.
   */
  heldCount?: number | null;
  /** A deficiency row exists on a visit older than the window. */
  olderCitation?: boolean;
  /** All-time last cited inspection, ISO yyyy-mm-dd. */
  lastCitationDate?: string | null;
  /** Oldest inspection date we hold, ISO yyyy-mm-dd. */
  earliestInspectionDate?: string | null;
  /** Inspection rows ever. `0` is an empty file, not a clean one. */
  inspectionRows?: number | null;
};

/**
 * A non-Texas home whose visits are all older than the 3-year window.
 * Names that the visits exist, so a window of zero is not a clean inspection.
 */
export const OLDER_INSPECTIONS_HELD =
  "No inspections in the last 3 years. The visits we hold are older.";

export type InspectionRecordsHeld = "none" | "older" | "window";

/**
 * Distinguish "no inspection rows" from "older visits only" using counts
 * the profile already loaded. Texas callers skip this and keep their own line.
 */
export function inspectionRecordsHeld(input: {
  windowInspectionCount: number;
  windowComplaintCount: number;
  hiddenOlderCount: number;
  lightDates: readonly (string | null | undefined)[];
  today?: string;
}): InspectionRecordsHeld {
  const today = input.today ?? todayIsoDate();
  const lightDates = input.lightDates.filter((date): date is string => Boolean(date));
  const lightInWindow = lightDates.some((date) => inspectionInProfileWindow(date, today));
  if (
    input.windowInspectionCount > 0 ||
    input.windowComplaintCount > 0 ||
    lightInWindow
  ) {
    return "window";
  }
  if (input.hiddenOlderCount > 0 || lightDates.length > 0) return "older";
  return "none";
}

/** Undefined for Texas, so Texas copy stays on its own branch. */
export function nonTexasRecordsHeld(input: {
  stateCode: string;
  windowInspectionCount: number;
  windowComplaintCount: number;
  hiddenOlderCount: number;
  lightDates: readonly (string | null | undefined)[];
  today?: string;
}): InspectionRecordsHeld | undefined {
  if (input.stateCode.toUpperCase() === "TX") return undefined;
  return inspectionRecordsHeld(input);
}

export function formatCopyDate(iso: string): string {
  return formatInspectionListDate(iso, "day");
}

/**
 * "<N> citations in the last 3 years", plus "Last citation <Mon D, YYYY>"
 * when an older deficiency row exists. When the rows we hold have no
 * citation, name the agency and the earliest inspection we hold.
 * Texas keeps its unpublished / not-published sentences.
 */
export function citationRecordPhrase(input: CitationRecordInput): string {
  if (input.inspectionRows != null && !hasAnyInspection(input.inspectionRows)) {
    return NO_INSPECTION_DATA_AVAILABLE;
  }
  const state = input.stateCode ?? "";
  if (orHomeWithholdsCitationClaims({ state })) {
    return OR_COUNTS_WITHHELD_LONG;
  }
  if (texasRecentResultsUnpublished(state, input.inspectionCount, input.windowCount)) {
    return TEXAS_RECENT_RESULTS;
  }
  if (state.toUpperCase() === "TX" && input.windowCount === 0) {
    return "HHSC has not published a citation count for this home in the last 3 years";
  }

  const n = input.windowCount;
  const noun = n === 1 ? "citation" : "citations";
  const windowPhrase = `${n} ${noun} in the last 3 years`;
  const last = input.lastCitationDate ? formatCopyDate(input.lastCitationDate) : null;

  // An empty 3-year window is not "0 citations". "Last citation" names a
  // deficiency row. A date with no row is an inspection date.
  if (input.inspectionCount < 1 && n === 0 && state.toUpperCase() !== "TX" && input.heldCount !== 0) {
    if (input.olderCitation === true && last) {
      return `No inspections in the last 3 years. Last citation ${last}`;
    }
    return "No inspections in the last 3 years";
  }

  if (input.heldCount === 0 && n === 0) {
    if (input.earliestInspectionDate) {
      return `No citations in the ${input.regulatorAbbr} records we hold since ${formatCopyDate(input.earliestInspectionDate)}`;
    }
    return `No citations in the ${input.regulatorAbbr} records we hold`;
  }

  if (input.olderCitation === true && last) {
    return `${windowPhrase}; Last citation ${last}`;
  }
  return windowPhrase;
}

const ASSISTED_LIVING_NOUN = new Set(["CO", "UT", "IL", "MN"]);

/**
 * States whose recorded basis is a memory-care license or certification.
 * Arizona Directed Care and Washington's contract wording are separate nouns.
 * A secure-bed count, a directory, or a training flag is not this set.
 */
const MEMORY_CARE_LICENSE_NOUN = new Set(["MN", "OR", "TX"]);

/**
 * Utah license noun from the stored license_type. Assisted living is used
 * only when that type says so. An empty type does not invent one.
 */
export function utahStoredLicenseNoun(licenseType: string | null | undefined): string {
  const type = licenseType?.trim() ?? "";
  if (/assisted living/i.test(type)) return "licensed assisted living home";
  if (/nursing care/i.test(type)) return "licensed nursing care facility";
  if (/^hospital$/i.test(type)) return "licensed hospital";
  if (type) return `licensed ${type.charAt(0).toLowerCase()}${type.slice(1)}`;
  return "licensed home";
}

/** Verdict and meta line when every visit we hold is outside the 3-year window. */
export function emptyWindowSummary(
  lastInspected: string | null | undefined,
  stateCode?: string | null,
): string {
  if (orHomeWithholdsCitationClaims({ state: stateCode })) return OR_COUNTS_WITHHELD_LONG;
  if (lastInspected) {
    return `No inspections in the last 3 years. Last inspected ${lastInspected}.`;
  }
  return "No inspections in the last 3 years.";
}

/**
 * "licensed memory care home" only for a state memory-care license
 * (Minnesota ALDC, Oregon's endorsement, Texas Alzheimer certification).
 * Otherwise the state's license noun.
 */
export function facilityPageNoun(input: {
  stateCode: string;
  basisRecorded: boolean;
  /** Caller already resolved a license noun (Arizona Personal Care, for example). */
  licenseNoun?: string | null;
  /** A nursing home is never described as memory care. */
  nursingHome?: boolean;
  /** Stored facilities.license_type. Utah uses it so secure beds do not name a care type. */
  licenseType?: string | null;
}): string {
  if (input.nursingHome) return "licensed nursing home";
  const supplied = input.licenseNoun?.trim();
  if (supplied) return supplied;
  const code = input.stateCode.toUpperCase();
  if (input.basisRecorded) {
    if (code === "AZ") return "Directed Care licensed home";
    if (code === "WA") return "licensed home that may serve residents with dementia";
    if (MEMORY_CARE_LICENSE_NOUN.has(code)) return "licensed memory care home";
    if (code === "UT") return utahStoredLicenseNoun(input.licenseType);
  }
  if (code === "CA") return "state-licensed residential care home for the elderly (RCFE)";
  if (ASSISTED_LIVING_NOUN.has(code)) return "state-licensed assisted living home";
  if (code === "AZ") return "licensed home";
  if (code === "WA" || code === "PA") return "licensed home";
  if (code === "TX") return "state-licensed assisted living facility";
  if (code === "OR") return "state-licensed residential care home";
  if (code === "MO") return "state-licensed assisted living or residential care home";
  return "state-licensed senior living home";
}

export const BASIS_NOT_RECORDED_SENTENCE =
  "StarlynnCare has not yet recorded a memory-care designation for this home from the state file.";

/**
 * Measured severity against the peer median. Null when either number is missing,
 * so the caller renders nothing.
 */
/** A home with no inspection row. Not a citation count and not a clean record. */
export const NO_INSPECTION_DATA_AVAILABLE = "No inspection data available";

/** A missing inspection date. This is not a citation count. */
export const NO_INSPECTION_DATE_WE_HOLD = "No inspection date in the records we hold";

/** A listing field the state file does not include. Not a citation count. */
export const NOT_IN_STATE_FILE = "Not in the state file we hold";

/**
 * The per-bed severity figure is only true when the peer group recorded
 * severity and the home's bed count is known. Missing severity is stored as
 * weight 1; missing beds are stored as 1 bed (`greatest(coalesce(beds, 1), 1)`).
 *
 * `memoryCareSeverityMeasured === false` hides the figure on the whole page,
 * including the overall layer, hero, meta, and JSON-LD. A family that just
 * read "severity is not compared" on one cohort must not then see a per-bed
 * number from a second cohort on the same page.
 */
export function severityFigureSupported(input: {
  severityMeasured?: boolean | null;
  memoryCareSeverityMeasured?: boolean | null;
  beds?: number | null;
}): boolean {
  if (input.severityMeasured === false) return false;
  if (input.memoryCareSeverityMeasured === false) return false;
  if (input.beds === null) return false;
  return true;
}

type SnapshotSeveritySource = {
  peer_set?: { n?: number | null } | null;
  severity_measured?: boolean | null;
  memory_care_severity_measured?: boolean | null;
  metrics?: {
    severity?: { value?: number | null; peer_median?: number | null };
  };
} | null | undefined;

/** Nulls the per-bed figure when the data cannot support it. */
export function snapshotSeverityForCopy(input: {
  peerN?: number | null;
  severityMeasured?: boolean | null;
  memoryCareSeverityMeasured?: boolean | null;
  beds?: number | null;
  value?: number | null;
  peerMedian?: number | null;
  noInspectionData?: boolean;
  draft?: boolean;
}): { value: number | null; peerMedian: number | null } {
  if (input.noInspectionData || input.draft) {
    return { value: null, peerMedian: null };
  }
  if ((input.peerN ?? 0) < 10) return { value: null, peerMedian: null };
  if (!severityFigureSupported(input)) return { value: null, peerMedian: null };
  return {
    value: input.value ?? null,
    peerMedian: input.peerMedian ?? null,
  };
}

/** Same guard, reading both layer flags off a snapshot payload. */
export function snapshotSeverityForCopyFromSnapshot(
  snapshot: SnapshotSeveritySource,
  extra: {
    beds?: number | null;
    noInspectionData?: boolean;
    draft?: boolean;
  },
): { value: number | null; peerMedian: number | null } {
  return snapshotSeverityForCopy({
    peerN: snapshot?.peer_set?.n,
    severityMeasured: snapshot?.severity_measured,
    memoryCareSeverityMeasured: snapshot?.memory_care_severity_measured,
    beds: extra.beds,
    value: snapshot?.metrics?.severity?.value,
    peerMedian: snapshot?.metrics?.severity?.peer_median,
    noInspectionData: extra.noInspectionData,
    draft: extra.draft,
  });
}

/**
 * Measured figure against the peer median. Null when either number is missing,
 * so the caller renders nothing.
 */
export function metricAgainstPeerMedian(input: {
  label: string;
  value: number | null | undefined;
  peerMedian: number | null | undefined;
  agencyShort: string;
  windowMonths?: number | null;
  /** False when bed count is unknown, so the group is not size-based. */
  bedsKnown?: boolean;
}): string | null {
  if (input.value == null || input.peerMedian == null) return null;
  if (!Number.isFinite(input.value) || !Number.isFinite(input.peerMedian)) return null;
  const months = input.windowMonths != null && input.windowMonths > 0 ? input.windowMonths : 36;
  const figure = (n: number) => n.toFixed(2);
  const peerLabel =
    input.bedsKnown === false ? "the peer median" : "a similar-size peer median";
  return `${input.label}: ${figure(input.value)}, against ${peerLabel} of ${figure(input.peerMedian)} (${input.agencyShort}, ${months} months)`;
}

export function weightedCitationsPerBedPhrase(input: {
  value: number | null | undefined;
  peerMedian: number | null | undefined;
  agencyShort: string;
  windowMonths?: number | null;
  bedsKnown?: boolean;
}): string | null {
  return metricAgainstPeerMedian({ ...input, label: "Weighted citations per bed" });
}

export function repeatSharePhrase(input: {
  value: number | null | undefined;
  peerMedian: number | null | undefined;
  agencyShort: string;
  windowMonths?: number | null;
  bedsKnown?: boolean;
}): string | null {
  return metricAgainstPeerMedian({
    ...input,
    label: "Repeat deficiencies as a share of total",
  });
}

export function deficiencyFrequencyPhrase(input: {
  value: number | null | undefined;
  peerMedian: number | null | undefined;
  agencyShort: string;
  windowMonths?: number | null;
  bedsKnown?: boolean;
}): string | null {
  return metricAgainstPeerMedian({
    ...input,
    label: "Deficiencies per inspection",
  });
}

/** Lines to print. An empty list means the card shows no comparison. */
export function peerMedianLines(input: {
  agencyShort: string;
  windowMonths?: number | null;
  severityValue?: number | null;
  severityPeerMedian?: number | null;
  repeatsValue?: number | null;
  repeatsPeerMedian?: number | null;
  frequencyValue?: number | null;
  frequencyPeerMedian?: number | null;
  bedsKnown?: boolean;
}): string[] {
  const shared = {
    agencyShort: input.agencyShort,
    windowMonths: input.windowMonths,
    bedsKnown: input.bedsKnown,
  };
  return [
    weightedCitationsPerBedPhrase({
      ...shared,
      value: input.severityValue,
      peerMedian: input.severityPeerMedian,
    }),
    repeatSharePhrase({
      ...shared,
      value: input.repeatsValue,
      peerMedian: input.repeatsPeerMedian,
    }),
    deficiencyFrequencyPhrase({
      ...shared,
      value: input.frequencyValue,
      peerMedian: input.frequencyPeerMedian,
    }),
  ].filter((line): line is string => line != null);
}

/**
 * Texas has not published a citation count for the profile window.
 * A slug (`texas`) and a code (`TX`) both count. Other states publish
 * the window these absence sentences describe.
 */
export function stateWithholdsWindowCitations(state: string | null | undefined): boolean {
  const value = (state ?? "").trim().toLowerCase();
  return value === "tx" || value === "texas";
}

/** Visit row with no loaded finding. Null when that state has not published the window. */
export function visitAbsenceLabel(state: string | null | undefined): string | null {
  if (stateWithholdsWindowCitations(state) || orHomeWithholdsCitationClaims({ state })) return null;
  return "No findings";
}

/** Timeline with no cited month. Null when that state has not published the window. */
export function timelineAbsenceLabel(state: string | null | undefined): string | null {
  if (stateWithholdsWindowCitations(state) || orHomeWithholdsCitationClaims({ state })) return null;
  return "No citation activity in this window.";
}

/** Scope grid whose cells are all zero. Null when that state has not published the window. */
export function scopeGridAbsenceLabel(state: string | null | undefined): string | null {
  if (stateWithholdsWindowCitations(state) || orHomeWithholdsCitationClaims({ state })) return null;
  return "No findings in the last 36 months.";
}

/** Listing card whose stored counts are zero. Null when that state has not published them. */
export function listAbsenceLabel(state: string | null | undefined): string | null {
  if (stateWithholdsWindowCitations(state) || orHomeWithholdsCitationClaims({ state })) return null;
  return "No citations on file (all years)";
}

/** Newest visit in `rowsNewestFirst` that has a deficiency row. */
export function newestCitedDate<T extends { id: string; inspection_date: string }>(
  rowsNewestFirst: readonly T[],
  citedIds: ReadonlySet<string>,
): T | null {
  return rowsNewestFirst.find((row) => citedIds.has(row.id)) ?? null;
}
