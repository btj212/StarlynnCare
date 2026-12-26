import type { SupabaseClient } from "@supabase/supabase-js";
import { inspectionDatePrecision } from "@/lib/facility/inspectionPrecision";
import { formatRecordDate, type DatePrecision } from "@/lib/format/formatRecordDate";

/**
 * Two dates per source for a state hub: the newest visit we hold, and the day
 * records were last added. They differ. Illinois records were added in November
 * 2026 and the newest visit is from May. `facilities.updated_at` is neither one,
 * so it is not used here.
 *
 * CMS nursing-home surveys load on their own schedule, so they get their own line.
 */
export type RecordDates = {
  newestVisit: string;
  /** Washington posts a month, not a day, for most reports. */
  newestVisitPrecision: DatePrecision;
  lastAdded: string;
};

export type StateRecordDates = {
  state: RecordDates | null;
  cms: RecordDates | null;
};

/** A visit row as the state headline count already reads it. */
export type VisitDateRow = {
  id: string;
  inspection_date?: string | null;
  created_at?: string | null;
  source_agency?: string | null;
};

type PickedDates = RecordDates & { visitId: string };

/**
 * A visit cannot be dated after the day it was loaded, so such a row is not
 * used for the newest visit.
 */
function pickDates(visits: VisitDateRow[]): PickedDates | null {
  let newest: { id: string; day: string } | null = null;
  let lastAdded: string | null = null;
  for (const row of visits) {
    if (!row.inspection_date || !row.created_at) continue;
    const day = row.inspection_date.slice(0, 10);
    const loaded = row.created_at.slice(0, 10);
    if (!lastAdded || loaded > lastAdded) lastAdded = loaded;
    if (day <= loaded && (!newest || day > newest.day)) newest = { id: row.id, day };
  }
  if (!newest || !lastAdded) return null;
  return { visitId: newest.id, newestVisit: newest.day, newestVisitPrecision: "day", lastAdded };
}

/** Washington posts a month for most reports, so its newest visit is looked up once. */
async function washingtonPrecision(supabase: SupabaseClient, picked: PickedDates): Promise<DatePrecision> {
  const { data, error } = await supabase
    .from("inspections")
    .select("washington:raw_data->washington, posted_month:raw_data->>posted_month")
    .eq("id", picked.visitId)
    .maybeSingle();
  // The first of a month is how a posted month is stored.
  if (error || !data) return picked.newestVisit.endsWith("-01") ? "month" : "day";
  const raw = data as unknown as { washington: boolean | null; posted_month: string | null };
  return inspectionDatePrecision({
    inspection_date: picked.newestVisit,
    raw_data: { washington: raw.washington ?? undefined, posted_month: raw.posted_month ?? undefined },
  });
}

/**
 * Dates from the visits the headline count already read. A query of its own
 * scanned the whole inspections table four times per page and timed out.
 */
export async function stateRecordDates(
  supabase: SupabaseClient,
  stateCode: string,
  visits: VisitDateRow[],
): Promise<StateRecordDates> {
  const state = pickDates(visits.filter((row) => row.source_agency !== "CMS"));
  const cms = pickDates(visits.filter((row) => row.source_agency === "CMS"));
  if (state && stateCode === "WA") state.newestVisitPrecision = await washingtonPrecision(supabase, state);
  return { state, cms };
}

function recordDateLine(source: string, dates: RecordDates): string {
  return `${source}: newest visit ${formatRecordDate(dates.newestVisit, dates.newestVisitPrecision)}, records last added ${formatRecordDate(dates.lastAdded)}`;
}

/** One line per source, state records first. Empty when no date was read. */
export function recordDateLines(dates: StateRecordDates | null | undefined, regulatorAbbr: string): string[] {
  const lines: string[] = [];
  if (dates?.state) lines.push(recordDateLine(`${regulatorAbbr} records`, dates.state));
  if (dates?.cms) lines.push(recordDateLine("CMS nursing home surveys", dates.cms));
  return lines;
}
