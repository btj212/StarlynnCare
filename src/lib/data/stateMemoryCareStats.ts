import { regulatorFor } from "@/lib/states/regulators";
import { unstable_cache } from "next/cache";
import type { SupabaseClient } from "@supabase/supabase-js";
import { COVERED_STATES } from "@/lib/states";
import { todayIsoDate } from "@/lib/data/inspectionDates";

/**
 * Live counts for /data. A serious citation is the same rule the city hubs
 * use: a Type A finding, or a finding stored at severity 3 or higher.
 * The serious column counts homes, not findings. All states come from one
 * SQL function (state_memory_care_stats, migration 0103); the old per-state
 * walk in 150-id batches ran past the 60 s build limit. A state with no
 * published homes gets a zero row.
 * findings and uncodedFindings are for the research report. /data does not show them.
 */

export type StateMemoryCareStat = {
  code: string;
  name: string;
  slug: string;
  regulatorLong: string;
  published: number;
  withInspection: number;
  seriousHomes: number;
  newestInspection: string | null;
  /** Findings in the last 24 months. Used to tell an unmeasured count from a measured one. */
  findings: number;
  /** Those findings with no citation class and no stored severity. */
  uncodedFindings: number;
};

export type StateMemoryCareStats = {
  cutoff: string;
  rows: StateMemoryCareStat[];
};

const OFFICES: Record<string, string> = {
  CA: "California Dept. of Social Services · Community Care Licensing",
  TX: "Texas Health and Human Services Commission",
  OR: "Oregon Dept. of Human Services · Office of Aging and People with Disabilities",
  WA: "Washington Dept. of Social and Health Services · ALTSA",
  MN: "Minnesota Dept. of Health",
  UT: "Utah Dept. of Health & Human Services · Division of Licensing and Background Checks",
  IL: "Illinois Dept. of Public Health · Division of Assisted Living",
  PA: "Pennsylvania Dept. of Human Services",
  AZ: "Arizona Dept. of Health Services · Bureau of Residential Facilities Licensing",
  MO: "Missouri Dept. of Health and Senior Services · Section for Long-Term Care Regulation",
  CO: "Colorado Department of Public Health and Environment",
};

const ID_PAGE = 1000;

const facilityIdCache = new Map<string, Promise<string[] | null>>();

/** One published-id list per state per day. A failed read is not kept. */
export function publishedFacilityIds(
  supabase: SupabaseClient,
  code: string,
): Promise<string[] | null> {
  const key = `${code.toUpperCase()}|${todayIsoDate()}`;
  const hit = facilityIdCache.get(key);
  if (hit) return hit;
  const pending = facilityIdsForState(supabase, code).then((ids) => {
    if (ids == null) facilityIdCache.delete(key);
    return ids;
  });
  facilityIdCache.set(key, pending);
  return pending;
}

export function seriousCitationCutoff(now = new Date()): string {
  const cutoff = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate()));
  cutoff.setUTCMonth(cutoff.getUTCMonth() - 24);
  return cutoff.toISOString().slice(0, 10);
}

/** A stored calendar day, labeled as a date and not as a review. */
export function formatRecordDate(iso: string | null | undefined): string | null {
  if (!iso) return null;
  const day = iso.slice(0, 10);
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(day);
  if (!match) return null;
  const date = new Date(Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3])));
  return new Intl.DateTimeFormat("en-US", {
    month: "long",
    day: "numeric",
    year: "numeric",
    timeZone: "UTC",
  }).format(date);
}

async function facilityIdsForState(
  supabase: SupabaseClient,
  code: string,
): Promise<string[] | null> {
  const ids: string[] = [];
  for (let from = 0; ; from += ID_PAGE) {
    const { data, error } = await supabase
      .from("facilities")
      .select("id")
      .eq("publishable", true)
      .eq("state_code", code)
      .order("id", { ascending: true })
      .range(from, from + ID_PAGE - 1);
    if (error) {
      console.error(`[stateMemoryCareStats] facility ids ${code}:`, error.message);
      return null;
    }
    const page = ((data ?? []) as Array<{ id: string }>).map((r) => r.id);
    ids.push(...page);
    if (page.length < ID_PAGE) break;
  }
  return ids;
}

let cachedStats: Promise<StateMemoryCareStats | null> | null = null;
let cachedStatsKey: string | null = null;

/** Tests only. A successful walk stays cached for the process otherwise. */
export function clearStateMemoryCareStatsCache(): void {
  cachedStats = null;
  cachedStatsKey = null;
  facilityIdCache.clear();
}

type StatsRow = {
  state_code: string;
  published: number;
  with_inspection: number;
  newest: string | null;
  findings: number;
  uncoded: number;
  serious_homes: number;
};

async function walkStateMemoryCareStats(
  supabase: SupabaseClient,
  cutoff: string,
  today: string,
): Promise<StateMemoryCareStats | null> {
  const { data, error } = await supabase.rpc("state_memory_care_stats", {
    p_cutoff: cutoff,
    p_today: today,
  });
  if (error || !Array.isArray(data)) {
    console.error("[stateMemoryCareStats] counts:", error?.message ?? "no rows");
    return null;
  }
  const byState = new Map((data as StatsRow[]).map((r) => [r.state_code.trim().toUpperCase(), r]));
  const rows: StateMemoryCareStat[] = COVERED_STATES.map((state) => {
    const r = byState.get(state.code);
    return {
      code: state.code,
      name: state.name,
      slug: state.slug,
      regulatorLong: OFFICES[state.code] ?? regulatorFor(state.code)?.long ?? state.name,
      published: r?.published ?? 0,
      withInspection: r?.with_inspection ?? 0,
      seriousHomes: r?.serious_homes ?? 0,
      newestInspection: r?.newest ? r.newest.slice(0, 10) : null,
      findings: r?.findings ?? 0,
      uncodedFindings: r?.uncoded ?? 0,
    };
  });
  return { cutoff, rows };
}

/** Thrown inside the data cache so a failed count is never stored. */
const STATS_UNAVAILABLE = "state memory care stats unavailable";

/**
 * One count per day across every server instance. The per-process memo above
 * still runs first, but each new Vercel instance and every ISR rebuild of
 * /data and /methodology used to run state_memory_care_stats again, and those
 * calls hit the anon role's 3 s timeout under load (four production errors,
 * 2026-12-18 to 2026-12-19, while the query takes about 0.5 s when idle).
 * A failed count throws, so Next does not store it. Outside a Next request
 * (the tsx tests) unstable_cache throws before the callback runs, so only
 * then is the walk called directly.
 */
async function walkThroughDataCache(
  supabase: SupabaseClient,
  cutoff: string,
  today: string,
): Promise<StateMemoryCareStats | null> {
  // Set once the callback starts. A failure after that is a failed count, not
  // a missing cache, so it is never retried here: a retry would double the
  // load during the very bursts that cause the timeouts.
  let walked = false;
  try {
    return await unstable_cache(
      async () => {
        walked = true;
        const result = await walkStateMemoryCareStats(supabase, cutoff, today);
        if (result == null) throw new Error(STATS_UNAVAILABLE);
        return result;
      },
      ["state-memory-care-stats", cutoff, today],
      { revalidate: 86_400, tags: ["state-memory-care-stats"] },
    )();
  } catch (err) {
    if (walked) {
      if (!(err instanceof Error && err.message === STATS_UNAVAILABLE)) {
        console.error("[stateMemoryCareStats] counts:", err instanceof Error ? err.message : err);
      }
      return null;
    }
    return walkStateMemoryCareStats(supabase, cutoff, today);
  }
}

export function loadStateMemoryCareStats(
  supabase: SupabaseClient,
): Promise<StateMemoryCareStats | null> {
  const cutoff = seriousCitationCutoff();
  const today = todayIsoDate();
  const key = `${cutoff}|${today}`;
  if (cachedStats && cachedStatsKey === key) return cachedStats;
  cachedStatsKey = key;
  const pending = walkThroughDataCache(supabase, cutoff, today).then((result) => {
    if (result == null && cachedStats === pending) {
      cachedStats = null;
      cachedStatsKey = null;
    }
    return result;
  });
  cachedStats = pending;
  return pending;
}
