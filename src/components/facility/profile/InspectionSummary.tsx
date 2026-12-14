import { PROFILE_CITATION_WINDOW_YEARS } from "@/lib/facility/citationWindow";
import { OR_COUNTS_WITHHELD_SHORT } from "@/lib/facility/orHold";
import {
  NO_INSPECTION_DATA_AVAILABLE,
  OLDER_INSPECTIONS_HELD,
  type InspectionRecordsHeld,
} from "@/lib/facility/pageCopy";
import { INSPECTION_RECORDS_UNAVAILABLE } from "@/lib/facility/recordAvailability";
import { TEXAS_RECENT_RESULTS } from "@/lib/facility/texasRecord";

type Props = {
  lastInspected: string | null;
  inspectionCount: number;
  citationCount: number;
  /** Washington complaint investigations in the same window. Not counted as inspections. */
  complaintCount?: number;
  /** Washington only. Printed when a complaint investigation is on file. */
  lastComplaintInvestigated?: string | null;
  /** California only. Type A and Type B counts from the same window as the headline. */
  distribution?: string | null;
  /** Texas, when the window has no published results. */
  texasRecordUrl?: string | null;
  /** No inspection row exists. The summary is the empty-file sentence only. */
  noInspectionData?: boolean;
  /** The citation file failed to load. Not an empty file and not a zero. */
  recordsUnavailable?: boolean;
  /**
   * Non-Texas. "none" is no inspection rows. "older" is visits, all of them
   * outside the 3-year window. Texas leaves this unset.
   */
  recordsHeld?: InspectionRecordsHeld | null;
  /**
   * Texas, when visits are on file and a citation count was not published.
   * The summary names that gap instead of a zero.
   */
  zeroCitationNote?: string | null;
  /**
   * Visits in the same window whose official type names a complaint and
   * another kind. The citation count in the sentence above stays as it is.
   */
  combinedNote?: string | null;
  /**
   * Oregon, while citation claims are withheld. The sentence names the
   * inspections and the short withheld line, and no citation count.
   */
  citationsWithheld?: boolean;
};

function countWord(count: number, singular: string, plural: string): string {
  return `${count} ${count === 1 ? singular : plural}`;
}

/** Shared with the previous-facility list so those lines match this summary. */
export const inspectionSummaryClassName =
  "mt-4 mb-0 max-w-[58ch] font-[family-name:var(--font-sans)] text-[15px] leading-snug text-ink-2";

/** Counts already loaded for the profile window. Nothing here is estimated. */
export function InspectionSummary({
  lastInspected,
  inspectionCount,
  citationCount,
  complaintCount = 0,
  lastComplaintInvestigated,
  distribution,
  texasRecordUrl,
  noInspectionData = false,
  recordsUnavailable = false,
  zeroCitationNote = null,
  combinedNote = null,
  recordsHeld = null,
  citationsWithheld = false,
}: Props) {
  const inspections = countWord(inspectionCount, "inspection", "inspections");
  const citations = countWord(citationCount, "citation", "citations");
  const unpublishedTexas = texasRecordUrl !== undefined && inspectionCount < 1 && citationCount < 1;
  const counts =
    zeroCitationNote && citationCount < 1
      ? `${inspections} in the last ${PROFILE_CITATION_WINDOW_YEARS} years. ${zeroCitationNote}`
      : complaintCount > 0
        ? `${inspections}, ${countWord(complaintCount, "complaint investigation", "complaint investigations")}, and ${citations}`
        : `${inspections} and ${citations}`;
  if (recordsUnavailable) {
    return <p className={inspectionSummaryClassName}>{INSPECTION_RECORDS_UNAVAILABLE}</p>;
  }
  if (noInspectionData) {
    return <p className={inspectionSummaryClassName}>{NO_INSPECTION_DATA_AVAILABLE}</p>;
  }
  // Every visit we hold is older than the window: not a clean 3 years.
  if (
    !unpublishedTexas &&
    recordsHeld === "older" &&
    inspectionCount < 1 &&
    complaintCount < 1
  ) {
    return (
      <p className={inspectionSummaryClassName}>
        {lastInspected ? `Last inspection ${lastInspected}. ` : null}
        {OLDER_INSPECTIONS_HELD}
      </p>
    );
  }
  if (citationsWithheld) {
    return (
      <p className={inspectionSummaryClassName}>
        {lastInspected ? `Last inspection ${lastInspected}. ` : null}
        {`${inspections} in the last ${PROFILE_CITATION_WINDOW_YEARS} years. ${OR_COUNTS_WITHHELD_SHORT}`}
      </p>
    );
  }
  return (
    <p className={inspectionSummaryClassName}>
      {lastInspected ? `Last inspection ${lastInspected}. ` : null}
      {lastComplaintInvestigated ? `Last complaint investigation ${lastComplaintInvestigated}. ` : null}
      {unpublishedTexas ? (
        <>
          {TEXAS_RECENT_RESULTS}{" "}
          {texasRecordUrl ? (
            <a href={texasRecordUrl} target="_blank" rel="noopener noreferrer" className="underline underline-offset-2">
              Texas HHS record
            </a>
          ) : null}
        </>
      ) : (
        <>
          {zeroCitationNote && citationCount < 1
            ? counts
            : `${counts} in the last ${PROFILE_CITATION_WINDOW_YEARS} years.`}
          {combinedNote ? ` ${combinedNote}` : null}
        </>
      )}
      {distribution ? ` ${distribution}` : null}
    </p>
  );
}
