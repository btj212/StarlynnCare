import { hasAnyInspection } from "@/lib/facility/inspectionPresence";
import { citationRecordPhrase, NO_INSPECTION_DATA_AVAILABLE } from "@/lib/facility/pageCopy";

/** Shown wherever a failed inspection or citation read would otherwise look like a zero. */
export const INSPECTION_RECORDS_UNAVAILABLE =
  "Inspection records could not be loaded right now. Please check back shortly.";

/** City hub title when the facility list itself did not load. No count. */
export function unavailableCityHubTitle(city: string, stateCode: string): string {
  return `${city}, ${stateCode} licensing inspection records`;
}

/**
 * True when this render must call connection() so Next does not store it.
 * That is only a failed facility or inspection read (`degraded`). A missing
 * snapshot is a normal page: the record renders without the comparison
 * block and the page is cached.
 */
export function profileSkipsStoredPage(profile: { degraded: boolean }): boolean {
  return profile.degraded;
}

/**
 * Robots for the facility page and the inspections page.
 * A degraded profile is noindex even when the thin-content gate would allow it.
 * `undefined` means the page stays indexable.
 */
export function facilityMetadataRobots(input: {
  draft: boolean;
  degraded: boolean;
  thin: boolean;
}): { index: false; follow: boolean } | undefined {
  if (input.draft) return { index: false, follow: false };
  if (input.degraded || input.thin) return { index: false, follow: true };
  return undefined;
}

/**
 * State facility list. A degraded load (failed counts, nothing cached) is
 * noindex. A good load, including a served last-good list, stays indexable.
 */
export function stateFacilitiesRobots(
  degraded: boolean,
): { index: false; follow: true } | undefined {
  const robots = facilityMetadataRobots({ draft: false, degraded, thin: false });
  if (!robots) return undefined;
  return { index: false, follow: true };
}

/**
 * Browse cards keep their homes when a citation count fails and nothing is
 * cached. The chips would otherwise read a partial zero as "No citations on file".
 */
export function browseCitationCountsUnavailable(
  countsIncomplete: boolean,
  servedStale: boolean,
): boolean {
  return countsIncomplete && !servedStale;
}

/**
 * The sentence an inspection or citation section prints.
 * A degraded profile never becomes a count, a clean record, or a Texas zero.
 */
export function citationSectionText(input: {
  degraded: boolean;
  stateCode: string;
  regulatorAbbr: string;
  windowCount: number;
  inspectionCount: number;
  heldCount: number;
  olderCitation: boolean;
  lastCitationDate: string | null;
  earliestInspectionDate: string | null;
  inspectionRows: number;
}): string {
  if (input.degraded) return INSPECTION_RECORDS_UNAVAILABLE;
  if (!hasAnyInspection(input.inspectionRows)) return NO_INSPECTION_DATA_AVAILABLE;
  return citationRecordPhrase({
    stateCode: input.stateCode,
    regulatorAbbr: input.regulatorAbbr,
    windowCount: input.windowCount,
    inspectionCount: input.inspectionCount,
    heldCount: input.heldCount,
    olderCitation: input.olderCitation,
    lastCitationDate: input.lastCitationDate,
    earliestInspectionDate: input.earliestInspectionDate,
    inspectionRows: input.inspectionRows,
  });
}
