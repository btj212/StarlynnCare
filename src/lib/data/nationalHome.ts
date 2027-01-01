import { dbCooldownOpen } from "@/lib/cache/failureCooldown";
import { settleLastGood } from "@/lib/cache/lastGood";
import { LruMap } from "@/lib/cache/lruMap";
import { countSeriousDeficiencies } from "@/lib/data/seriousDeficiencyCount";
import { tryPublicSupabaseClient } from "@/lib/supabase/server";
import { COVERED_STATES, HIDDEN_STATE_CODES, isHiddenState, stateFromCode } from "@/lib/states";
import { pendingOnlineStates } from "@/lib/states/online";
import { canonicalCitySlug } from "@/lib/redirects/saintCityAliases";
import { displayCityName } from "@/lib/resolveListingRegion";
import { quoteHomesOnPage } from "@/lib/city-hub/dedupe";
import { AZ_SMALL_BED_LIMIT, cityHubPageExists, facilityListedOnHub } from "@/lib/seo/indexability";
import { loadLatestInspectionDates, todayIsoDate } from "@/lib/data/inspectionDates";
import { collectInPages } from "@/lib/data/pageSelect";

export type NationalStateSummary = {
  stateSlug: string;
  stateCode: string;
  stateName: string;
  facilityCount: number;
  cityCount: number;
};

export type NationalCityRow = {
  name: string;
  slug: string;
  count: number;
  stateSlug: string;
  stateCode: string;
};

export type NationalHomeData = {
  totalFacilities: number;
  totalInspections: number;
  totalSevereCitations: number;
  lastRefreshed: string | null;
  states: NationalStateSummary[];
  topCities: NationalCityRow[];
  sampleReviews: Array<{
    id: string;
    body: string;
    rating: number;
    reviewer_name: string | null;
    facility_name: string | null;
    facility_city: string | null;
    created_at: string;
  }>;
  /** Set when a count query failed and no earlier complete payload exists. */
  fetchError?: string | null;
};

const nationalMemory = new LruMap<string, NationalHomeData>(1);

function rememberNational(data: NationalHomeData): NationalHomeData {
  const settled = settleLastGood({
    key: "national",
    value: data,
    good: !data.fetchError,
    store: nationalMemory,
    now: Date.now(),
  });
  if (settled.servedStale) return { ...settled.value, fetchError: null };
  return settled.value;
}

/**
 * Loads data for the national homepage.
 * - Total counts across all covered states.
 * - Per-state facility + city counts for the "States we cover" grid.
 * - Top 24 cities globally with correct state slug for link generation.
 */
export async function loadNationalHomeData(): Promise<NationalHomeData> {
  const fallback: NationalHomeData = {
    totalFacilities: 0,
    totalInspections: 0,
    totalSevereCitations: 0,
    lastRefreshed: null,
    states: COVERED_STATES.map((s) => ({
      stateSlug: s.slug,
      stateCode: s.code,
      stateName: s.name,
      facilityCount: 0,
      cityCount: 0,
    })),
    topCities: [],
    sampleReviews: [],
  };

  if (dbCooldownOpen(Date.now())) {
    const cached = nationalMemory.get("national");
    if (cached) return { ...cached, fetchError: null };
    return { ...fallback, fetchError: "database cooldown" };
  }

  const supabase = tryPublicSupabaseClient();
  if (!supabase) return fallback;

  // Facilities = publishable (the indexed set). Inspections = every parsed
  // report we hold, including unpublished homes — the card says "parsed and dated".
  // A state that is loaded but not switched on is taken back out of every count.
  const coveredCodes = COVERED_STATES.map((s) => s.code);
  const pending = pendingOnlineStates();
  const uncounted = [...HIDDEN_STATE_CODES, ...pending];
  const [facRes, inspRes, pendingInspRes, totalSevereCitations, hiddenSevere, refreshRes] = await Promise.all([
    supabase.from("facilities").select("*", { count: "exact", head: true }).eq("publishable", true).in("state_code", coveredCodes),
    supabase.from("inspections").select("*", { count: "exact", head: true }).lte("inspection_date", todayIsoDate()),
    supabase
      .from("inspections")
      .select("id, facilities!inner(state_code)", { count: "exact", head: true })
      .lte("inspection_date", todayIsoDate())
      .in("facilities.state_code", pending),
    countSeriousDeficiencies(supabase),
    Promise.all(
      uncounted.map((code) => countSeriousDeficiencies(supabase, { stateCode: code })),
    ),
    supabase.from("facilities").select("updated_at").eq("publishable", true).in("state_code", coveredCodes).order("updated_at", { ascending: false }).limit(1).maybeSingle(),
  ]);

  const hiddenSevereTotal = hiddenSevere.every((count) => count != null)
    ? hiddenSevere.reduce((sum, count) => sum + (count ?? 0), 0)
    : null;
  const countError =
    facRes.error?.message ??
    inspRes.error?.message ??
    pendingInspRes.error?.message ??
    refreshRes.error?.message ??
    (totalSevereCitations == null || hiddenSevereTotal == null ? "count_serious_deficiencies failed" : null);
  if (countError) {
    console.error(`[national home] count query failed: ${countError}`);
    return rememberNational({ ...fallback, fetchError: countError });
  }

  const totalFacilities = facRes.count ?? 0;
  const totalInspections = Math.max(0, (inspRes.count ?? 0) - (pendingInspRes.count ?? 0));
  const severeCount = Math.max(0, (totalSevereCitations ?? 0) - (hiddenSevereTotal ?? 0));
  const lastUpdated = refreshRes.data?.updated_at as string | null;
  const lastRefreshed = lastUpdated ? new Date(lastUpdated).toISOString().split("T")[0] : null;

  // Per-state counts via HEAD requests (bypass 1000-row PostgREST cap).
  // City rows are fully paginated — a 5,000-row cap would drop ~571 homes.
  const COVERED_STATE_CODES = COVERED_STATES.map((s) => s.code);
  const [stateCountResults, cityRows] = await Promise.all([
    Promise.all(
      COVERED_STATE_CODES.map((code) =>
        supabase
          .from("facilities")
          .select("*", { count: "exact", head: true })
          .eq("publishable", true)
          .eq("state_code", code)
          .then((r) => ({ code, count: r.count ?? 0, error: r.error?.message ?? null }))
      )
    ),
    loadPublishableCityRows(supabase),
  ]);
  const stateCountError = stateCountResults.find((row) => row.error)?.error ?? null;
  if (stateCountError || cityRows.error) {
    const message = stateCountError ?? cityRows.error ?? "state list failed";
    console.error(`[national home] state list failed: ${message}`);
    return rememberNational({ ...fallback, fetchError: message });
  }

  // Build per-state stats from exact HEAD counts
  const stateFacilityCounts = new Map<string, number>(
    stateCountResults.map(({ code, count }) => [code, count])
  );
  const citySourceRows = cityRows.rows;

  // Build city sets and leaderboard from paginated rows
  const stateCitySets = new Map<string, Set<string>>();
  const cityBuckets = new Map<string, { slug: string; name: string; count: number; stateCode: string }>();
  const listedByCity = new Map<string, CityRow[]>();
  const azSmallIds = citySourceRows
    .filter(
      (row) =>
        row.state_code === "AZ" &&
        row.beds != null &&
        row.beds <= AZ_SMALL_BED_LIMIT,
    )
    .map((row) => row.id);
  const azSmallCited = await azSmallCitationIds(supabase, azSmallIds);
  if (azSmallCited.error) {
    console.error(`[national home] AZ citation probe failed: ${azSmallCited.error}`);
    return rememberNational({ ...fallback, fetchError: azSmallCited.error });
  }
  const waIds = citySourceRows.filter((row) => row.state_code === "WA").map((row) => row.id);
  const otherIds = citySourceRows.filter((row) => row.state_code !== "WA").map((row) => row.id);
  const [waDates, otherDates] = await Promise.all([
    loadLatestInspectionDates(supabase, waIds, { excludeComplaints: true }),
    loadLatestInspectionDates(supabase, otherIds),
  ]);
  const lastInspByFac = new Map([...otherDates, ...waDates]);

  for (const row of citySourceRows) {
    const code = row.state_code;
    const citySlug = row.city_slug ? canonicalCitySlug(code, row.city_slug) : "";
    if (!code || !citySlug || isHiddenState(code)) continue;

    // Same listed set as the city page. A city with no listed home has no hub page.
    const listed = facilityListedOnHub({
      stateCode: code,
      beds: row.beds,
      deficiencyCount: azSmallCited.cited.has(row.id) ? 1 : 0,
      inspectionCount: lastInspByFac.has(row.id) ? 1 : 0,
    });
    if (!listed) continue;

    const cityKey = `${code}:${citySlug}`;
    const list = listedByCity.get(cityKey);
    if (list) list.push(row);
    else listedByCity.set(cityKey, [row]);
  }

  for (const [, list] of listedByCity) {
    const code = list[0]?.state_code;
    const citySlug = list[0]?.city_slug ? canonicalCitySlug(code, list[0].city_slug) : "";
    if (!code || !citySlug) continue;
    const quoted = quoteHomesOnPage(
      list.map((row) => ({
        id: row.id,
        name: row.name ?? "",
        zip: row.zip,
        inspections: 0,
        total_citations: 0,
      })),
      code,
    );
    if (!cityHubPageExists(quoted.length)) continue;

    if (!stateCitySets.has(code)) stateCitySets.set(code, new Set());
    stateCitySets.get(code)!.add(citySlug);

    cityBuckets.set(`${code}:${citySlug}`, {
      slug: citySlug,
      name:
        displayCityName(list.find((row) => row.city?.trim())?.city, citySlug) || citySlug,
      count: quoted.length,
      stateCode: code,
    });
  }

  const topCities: NationalCityRow[] = Array.from(cityBuckets.values())
    .sort((a, b) => b.count - a.count)
    .slice(0, 24)
    .map(({ slug, name, count, stateCode }) => {
      const stateInfo = stateFromCode(stateCode);
      return {
        name,
        slug,
        count,
        stateCode,
        stateSlug: stateInfo?.slug ?? stateCode.toLowerCase(),
      };
    });

  // Build state summaries
  const states: NationalStateSummary[] = COVERED_STATES.map((s) => ({
    stateSlug: s.slug,
    stateCode: s.code,
    stateName: s.name,
    facilityCount: stateFacilityCounts.get(s.code) ?? 0,
    cityCount: stateCitySets.get(s.code)?.size ?? 0,
  }));

  // Sample reviews
  const { data: reviewRows } = await supabase
    .from("reviews")
    .select("id, overall_summary, rating, reviewer_name, created_at, facility_id")
    .eq("published", true)
    .order("created_at", { ascending: false })
    .limit(3);

  const sampleReviews: NationalHomeData["sampleReviews"] = [];
  for (const r of reviewRows ?? []) {
    const { data: fac } = await supabase.from("facilities").select("name, city").eq("id", r.facility_id).single();
    sampleReviews.push({
      id: r.id,
      body: r.overall_summary ?? "",
      rating: r.rating,
      reviewer_name: r.reviewer_name ?? null,
      facility_name: fac?.name ?? null,
      facility_city: fac?.city ?? null,
      created_at: r.created_at,
    });
  }

  return rememberNational({
    totalFacilities,
    totalInspections,
    totalSevereCitations: severeCount,
    lastRefreshed,
    states,
    topCities,
    sampleReviews,
  });
}

type CityRow = {
  id: string;
  state_code: string;
  city_slug: string | null;
  city: string | null;
  name: string | null;
  zip: string | null;
  beds: number | null;
};

async function loadPublishableCityRows(
  supabase: NonNullable<ReturnType<typeof tryPublicSupabaseClient>>,
): Promise<{ rows: CityRow[]; error: string | null }> {
  const pageSize = 1000;
  const rows: CityRow[] = [];
  for (let from = 0; ; from += pageSize) {
    const { data, error } = await supabase
      .from("facilities")
      .select("id, state_code, city_slug, city, name, zip, beds")
      .eq("publishable", true)
      .order("id")
      .range(from, from + pageSize - 1);
    if (error) {
      console.error("[nationalHome] city page failed:", error.message);
      return { rows: [], error: error.message };
    }
    const page = (data ?? []) as CityRow[];
    rows.push(...page);
    if (page.length < pageSize) break;
  }
  return { rows, error: null };
}

/** AZ small homes with at least one cited inspection — needed for sitemap-listed city counts. */
async function azSmallCitationIds(
  supabase: NonNullable<ReturnType<typeof tryPublicSupabaseClient>>,
  facilityIds: string[],
): Promise<{ cited: Set<string>; error: string | null }> {
  const cited = new Set<string>();
  const chunkSize = 150;
  for (let i = 0; i < facilityIds.length; i += chunkSize) {
    const chunk = facilityIds.slice(i, i + chunkSize);
    const page = await collectInPages<{ facility_id: string }>((from, to) =>
      supabase
        .from("inspections")
        .select("facility_id, total_deficiency_count")
        .in("facility_id", chunk)
        .gt("total_deficiency_count", 0)
        .order("id", { ascending: true })
        .range(from, to),
    );
    if (page.error) {
      console.error("[nationalHome] AZ citation probe failed:", page.error);
      return { cited, error: page.error };
    }
    for (const row of page.rows) {
      if (row.facility_id) cited.add(row.facility_id);
    }
  }
  return { cited, error: null };
}
