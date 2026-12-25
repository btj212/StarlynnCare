import type { SupabaseClient } from "@supabase/supabase-js";
import { todayIsoDate } from "@/lib/data/inspectionDates";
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

export type VisitDateRow = {
  inspection_date: string | null;
  created_at: string | null;
  washington?: boolean | null;
  posted_month?: string | null;
};

/** Rows read for the newest visit, so a few misdated rows cannot hide it. */
const NEWEST_ROWS = 20;

/**
 * `newest` is sorted by visit date and `added` by load time, both newest first.
 * A visit cannot be dated after the day it was loaded, so such a row is skipped.
 */
export function pickRecordDates(newest: VisitDateRow[], added: VisitDateRow[]): RecordDates | null {
  const visit = newest.find(
    (row) => row.inspection_date && row.created_at && row.inspection_date <= row.created_at.slice(0, 10),
  );
  const load = added.find((row) => row.created_at);
  if (!visit?.inspection_date || !load?.created_at) return null;
  return {
    newestVisit: visit.inspection_date.slice(0, 10),
    newestVisitPrecision: inspectionDatePrecision({
      inspection_date: visit.inspection_date,
      raw_data: { washington: visit.washington ?? undefined, posted_month: visit.posted_month ?? undefined },
    }),
    lastAdded: load.created_at.slice(0, 10),
  };
}

/**
 * The public role stops a query at 3 seconds. California's first uncached read
 * takes longer than that, and a repeat takes about half a second.
 */
const READ_ATTEMPTS = 3;

/** Null when a read fails. The hub then shows no date instead of a wrong one. */
export async function loadStateRecordDates(
  supabase: SupabaseClient,
  stateCode: string,
): Promise<StateRecordDates | null> {
  const today = todayIsoDate();

  async function readRows(cms: boolean, column: "inspection_date" | "created_at", limit: number) {
    const base = supabase
      .from("inspections")
      .select(
        "inspection_date, created_at, washington:raw_data->washington, posted_month:raw_data->>posted_month, facilities!inner(state_code, publishable)",
      )
      .eq("facilities.state_code", stateCode)
      .eq("facilities.publishable", true)
      .lte("inspection_date", today);
    const { data, error } = await (cms ? base.eq("source_agency", "CMS") : base.neq("source_agency", "CMS"))
      .order(column, { ascending: false })
      .limit(limit);
    if (error) throw new Error(error.message);
    return (data ?? []) as unknown as VisitDateRow[];
  }

  async function rows(cms: boolean, column: "inspection_date" | "created_at", limit: number) {
    for (let attempt = 1; ; attempt += 1) {
      try {
        return await readRows(cms, column, limit);
      } catch (err) {
        if (attempt >= READ_ATTEMPTS) throw err;
      }
    }
  }

  try {
    const [stateNewest, stateAdded, cmsNewest, cmsAdded] = await Promise.all([
      rows(false, "inspection_date", NEWEST_ROWS),
      rows(false, "created_at", 1),
      rows(true, "inspection_date", NEWEST_ROWS),
      rows(true, "created_at", 1),
    ]);
    return {
      state: pickRecordDates(stateNewest, stateAdded),
      cms: pickRecordDates(cmsNewest, cmsAdded),
    };
  } catch (err) {
    console.error(`[state hub] record dates ${stateCode}:`, err instanceof Error ? err.message : err);
    return null;
  }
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
