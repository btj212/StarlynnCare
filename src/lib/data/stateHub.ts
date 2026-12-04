import { dbCooldownOpen } from "@/lib/cache/failureCooldown";
import { settleLastGood } from "@/lib/cache/lastGood";
import { LruMap } from "@/lib/cache/lruMap";
import { quoteHomesOnPage } from "@/lib/city-hub/dedupe";
import { regionsForState } from "@/lib/regions";
import { cityHubPageExists } from "@/lib/seo/indexability";
import { tryPublicSupabaseClient } from "@/lib/supabase/server";
import {
  comparisonFieldsFromSnapshot,
  type HomeSampleFacility,
} from "@/components/home/homeSampleFacilityTypes";
import type { CareCategory } from "@/lib/types";
import { stateFromCode } from "@/lib/states";
import { todayIsoDate } from "@/lib/data/inspectionDates";

/** §02 rotates through this many publishable facilities. The state page is stored for six hours, so this set changes with that window. */
export const SAMPLE_CARD_ROTATION_COUNT = 10;

type PublishableCityRow = {
  id: string;
  name: string | null;
  zip: string | null;
  city: string | null;
  city_slug: string | null;
  capacity_tier: string | null;
};

/**
 * Every publishable home's city, past PostgREST's 1000-row cap. An unpaged
 * select was why Arizona city cards (Mesa) showed a partial count.
 */
export async function loadPublishableCityRows(
  supabase: NonNullable<ReturnType<typeof tryPublicSupabaseClient>>,
  stateCode: string,
): Promise<{ rows: PublishableCityRow[]; error: string | null }> {
  const pageSize = 1000;
  const rows: PublishableCityRow[] = [];
  for (let from = 0; ; from += pageSize) {
    const { data, error } = await supabase
      .from("facilities")
      .select("id, name, zip, city, city_slug, capacity_tier")
      .eq("state_code", stateCode)
      .eq("publishable", true)
      .order("id")
      .range(from, from + pageSize - 1);
    if (error) return { rows, error: error.message };
    const page = (data ?? []) as PublishableCityRow[];
    rows.push(...page);
    if (page.length < pageSize) break;
  }
  return { rows, error: null };
}

function asQuotedHome(row: PublishableCityRow) {
  return {
    ...row,
    name: row.name ?? "",
    inspections: 0,
    total_citations: 0,
  };
}

/** Homes a city or county page lists, so a card count matches that page. */
function quotedRows(rows: PublishableCityRow[], stateCode: string): PublishableCityRow[] {
  return quoteHomesOnPage(rows.map(asQuotedHome), stateCode);
}

function cityTallies(
  rows: PublishableCityRow[],
  stateCode: string,
): Map<string, { name: string; slug: string; count: number }> {
  const bySlug = new Map<string, PublishableCityRow[]>();
  for (const row of rows) {
    const slug = row.city_slug ?? "";
    if (!slug) continue;
    const list = bySlug.get(slug);
    if (list) list.push(row);
    else bySlug.set(slug, [row]);
  }

  const cityMap = new Map<string, { name: string; slug: string; count: number }>();
  for (const [slug, list] of bySlug) {
    const quoted = quotedRows(list, stateCode);
    if (!cityHubPageExists(quoted.length)) continue;
    const name = quoted.find((row) => row.city?.trim())?.city?.trim() || slug;
    cityMap.set(slug, { name, slug, count: quoted.length });
  }
  return cityMap;
}

/** Deterministic shuffle — same cohort for the ~1h ISR window. */
export function seededShuffle<T>(items: T[], seed: number): T[] {
  let s = seed >>> 0;
  if (s === 0) s = 0x9e3779b9;
  const out = [...items];
  const rnd = () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 4294967296;
  };
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(rnd() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out;
}

export type CountyRow = {
  name: string;
  slug: string;
  count: number;
  cities: number;
};

export type CityRow = {
  name: string;
  slug: string;
  count: number;
  /** Populated by loadStateHubData / loadNationalHomeData to build correct href. */
  stateSlug?: string;
};

export type StateHubData = {
  stats: {
    facilities: number;
    inspections: number;
    severeCitations: number;
    lastRefreshed: string | null;
    firstPublishedAt: string | null;
  };
  gradeCardFacilities: HomeSampleFacility[];
  counties: CountyRow[];
  topCities: CityRow[];
  sampleReviews: Array<{
    id: string;
    body: string;
    rating: number;
    reviewer_name: string | null;
    facility_name: string | null;
    facility_city: string | null;
    created_at: string;
  }>;
  /**
   * Set when a count query failed and no earlier complete payload exists.
   * Callers call `connection()` so that render is not stored.
   */
  fetchError?: string | null;
};

/** One payload per state. The objects are the hub's headline stats, not every home. */
const STATE_HUB_LAST_GOOD_CAP = 16;
const stateHubMemory = new LruMap<string, StateHubData>(STATE_HUB_LAST_GOOD_CAP);

function rememberStateHub(stateCode: string, data: StateHubData): StateHubData {
  const good = !data.fetchError;
  const settled = settleLastGood({
    key: stateCode,
    value: data,
    good,
    store: stateHubMemory,
    now: Date.now(),
  });
  if (settled.servedStale) return { ...settled.value, fetchError: null };
  return settled.value;
}

function stateHubFromCooldown(stateCode: string, fallback: StateHubData): StateHubData | null {
  if (!dbCooldownOpen(Date.now())) return null;
  const cached = stateHubMemory.get(stateCode);
  if (cached) return { ...cached, fetchError: null };
  return { ...fallback, fetchError: "database cooldown" };
}

/** Legacy alias — CaliforniaStateHubData is identical to StateHubData. */
export type CaliforniaStateHubData = StateHubData;

/**
 * Loads homepage / California rich-hub data.
 * Mirrors legacy `loadHomeData` in `src/app/page.tsx` — global stats + CA county rollups + global city leaderboard + recent reviews.
 */
export async function loadCaliforniaStateHubData(): Promise<CaliforniaStateHubData> {
  const fallback: CaliforniaStateHubData = {
    stats: { facilities: 0, inspections: 0, severeCitations: 0, lastRefreshed: null, firstPublishedAt: null },
    gradeCardFacilities: [],
    counties: [],
    topCities: [],
    sampleReviews: [],
  };

  const cooled = stateHubFromCooldown("CA", fallback);
  if (cooled) return cooled;

  const supabase = tryPublicSupabaseClient();
  if (!supabase) return fallback;

  const [facRes, inspRes, sevRes, refreshRes, firstRes] = await Promise.all([
    supabase.from("facilities").select("id", { count: "exact", head: true }).eq("publishable", true).eq("state_code", "CA"),
    supabase.from("inspections").select("id", { count: "exact", head: true }),
    supabase.from("deficiencies").select("id", { count: "exact", head: true }).gte("severity", 3),
    supabase.from("facilities").select("updated_at").eq("publishable", true).eq("state_code", "CA").order("updated_at", { ascending: false }).limit(1).maybeSingle(),
    supabase.from("facilities").select("created_at").eq("publishable", true).eq("state_code", "CA").order("created_at", { ascending: true }).limit(1).maybeSingle(),
  ]);

  const countError =
    facRes.error?.message ??
    inspRes.error?.message ??
    sevRes.error?.message ??
    refreshRes.error?.message ??
    firstRes.error?.message ??
    null;
  if (countError) {
    console.error(`[state hub] count query failed: ${countError}`);
    return rememberStateHub("CA", { ...fallback, fetchError: countError });
  }

  const facilityCount = facRes.count ?? 0;
  const inspCount = inspRes.count ?? 0;
  const sevCount = sevRes.count ?? 0;
  const lastUpdated = refreshRes.data?.updated_at as string | null;
  const lastRefreshed = lastUpdated
    ? new Date(lastUpdated).toISOString().split("T")[0]
    : null;
  const firstCreated = firstRes.data?.created_at as string | null;
  const firstPublishedAt = firstCreated ? new Date(firstCreated).toISOString() : null;

  const { data: idRows, error: idError } = await supabase
    .from("facilities")
    .select("id")
    .eq("publishable", true)
    .eq("state_code", "CA");
  if (idError) {
    console.error(`[state hub] facility id query failed: ${idError.message}`);
    return rememberStateHub("CA", { ...fallback, fetchError: idError.message });
  }

  const allIds = (idRows ?? []).map((r: { id: string }) => r.id);
  const hourSeed = Math.floor(Date.now() / 3600000);
  const pickedIds = seededShuffle(allIds, hourSeed).slice(0, SAMPLE_CARD_ROTATION_COUNT);

  let gradeCardFacilities: HomeSampleFacility[] = [];
  if (pickedIds.length > 0) {
    const { data: pickedRows, error: pickedError } = await supabase
      .from("facilities")
      .select(
        "id, name, city, state_code, slug, city_slug, license_number, beds, care_category",
      )
      .in("id", pickedIds);
    if (pickedError) {
      console.error(`[state hub] sample homes query failed: ${pickedError.message}`);
      return rememberStateHub("CA", { ...fallback, fetchError: pickedError.message });
    }

    const rowById = new Map(
      (pickedRows ?? []).map((r) => [r.id as string, r]),
    );
    const ordered = pickedIds
      .map((id) => rowById.get(id))
      .filter((r): r is NonNullable<typeof r> => r != null);

    gradeCardFacilities = (
      await Promise.all(
        ordered.map(async (picked) => {
          const { data: snap } = await supabase.rpc("facility_snapshot", {
            p_facility_id: picked.id,
          });
          return {
            ...picked,
            care_category: picked.care_category as CareCategory,
            ...comparisonFieldsFromSnapshot(snap),
          } satisfies HomeSampleFacility;
        }),
      )
    ).filter(Boolean);
  }

  const { rows: citySourceRows, error: cityRowError } = await loadPublishableCityRows(supabase, "CA");
  if (cityRowError) {
    console.error(`[state hub] city rows failed: ${cityRowError}`);
    return rememberStateHub("CA", { ...fallback, fetchError: cityRowError });
  }
  const cityMap = cityTallies(citySourceRows, "CA");

  const counties: CountyRow[] = regionsForState("CA")
    .filter((r) => r.kind === "county")
    .map((region) => {
      const slugSet = new Set(region.citySlugs);
      const count = quotedRows(
        citySourceRows.filter((row) => row.city_slug && slugSet.has(row.city_slug)),
        "CA",
      ).length;
      const citiesWithData = region.citySlugs.filter((s) => cityMap.has(s)).length;
      return {
        name: region.name,
        slug: region.slug,
        count,
        cities: citiesWithData,
      };
    })
    .filter((c) => cityHubPageExists(c.count));

  const topCities = Array.from(cityMap.values())
    .sort((a, b) => b.count - a.count)
    .slice(0, 24);

  const { data: reviewRows } = await supabase
    .from("reviews")
    .select("id, body, rating, reviewer_name, created_at, facility_id")
    .eq("status", "published")
    .order("created_at", { ascending: false })
    .limit(3);

  const sampleReviews: CaliforniaStateHubData["sampleReviews"] = [];
  for (const r of reviewRows ?? []) {
    const { data: fac } = await supabase
      .from("facilities")
      .select("name, city")
      .eq("id", r.facility_id)
      .single();
    sampleReviews.push({
      id: r.id,
      body: r.body,
      rating: r.rating,
      reviewer_name: r.reviewer_name ?? null,
      facility_name: fac?.name ?? null,
      facility_city: fac?.city ?? null,
      created_at: r.created_at,
    });
  }

  return rememberStateHub("CA", {
    stats: { facilities: facilityCount, inspections: inspCount, severeCitations: sevCount, lastRefreshed, firstPublishedAt },
    gradeCardFacilities,
    counties,
    topCities,
    sampleReviews,
  });
}

/**
 * Generic state hub data loader.
 * Mirrors loadCaliforniaStateHubData but scoped to any state via stateCode.
 */
export async function loadStateHubData(stateCode: string): Promise<StateHubData> {
  const stateSlug = stateFromCode(stateCode)?.slug ?? stateCode.toLowerCase();
  const fallback: StateHubData = {
    stats: { facilities: 0, inspections: 0, severeCitations: 0, lastRefreshed: null, firstPublishedAt: null },
    gradeCardFacilities: [],
    counties: [],
    topCities: [],
    sampleReviews: [],
  };

  const cooled = stateHubFromCooldown(stateCode, fallback);
  if (cooled) return cooled;

  const supabase = tryPublicSupabaseClient();
  if (!supabase) return fallback;

  const [facRes, refreshRes, firstRes, idRes] = await Promise.all([
    supabase.from("facilities").select("id", { count: "exact", head: true }).eq("publishable", true).eq("state_code", stateCode),
    supabase.from("facilities").select("updated_at").eq("publishable", true).eq("state_code", stateCode).order("updated_at", { ascending: false }).limit(1).maybeSingle(),
    supabase.from("facilities").select("created_at").eq("publishable", true).eq("state_code", stateCode).order("created_at", { ascending: true }).limit(1).maybeSingle(),
    supabase.from("facilities").select("id").eq("publishable", true).eq("state_code", stateCode),
  ]);

  const countError =
    facRes.error?.message ??
    refreshRes.error?.message ??
    firstRes.error?.message ??
    idRes.error?.message ??
    null;
  if (countError) {
    console.error(`[state hub] count query failed: ${countError}`);
    return rememberStateHub(stateCode, { ...fallback, fetchError: countError });
  }

  const facilityCount = facRes.count ?? 0;
  const lastUpdated = refreshRes.data?.updated_at as string | null;
  const lastRefreshed = lastUpdated ? new Date(lastUpdated).toISOString().split("T")[0] : null;
  const firstCreated = firstRes.data?.created_at as string | null;
  const firstPublishedAt = firstCreated ? new Date(firstCreated).toISOString() : null;

  const idRows = idRes.data ?? [];
  const allIds = idRows.map((r: { id: string }) => r.id);

  // Chunk helper — PostgREST .in() is URL-encoded; batching avoids length limits
  // when a state has many facilities (e.g. AZ with 1,900+).
  function chunk<T>(arr: T[], size: number): T[][] {
    const out: T[][] = [];
    for (let i = 0; i < arr.length; i += size) out.push(arr.slice(i, i + size));
    return out;
  }

  // Fetch inspection count scoped to this state's facilities
  let inspCount = 0;
  let sevCount = 0;
  if (allIds.length > 0) {
    const ID_BATCH = 200;
    const idChunks = chunk(allIds, ID_BATCH);

    const inspCounts = await Promise.all(
      idChunks.map((ids) =>
        supabase
          .from("inspections")
          .select("id", { count: "exact", head: true })
          .in("facility_id", ids)
          .lte("inspection_date", todayIsoDate())
          .then((r) => ({ count: r.count ?? 0, error: r.error?.message ?? null }))
      )
    );
    const inspError = inspCounts.find((row) => row.error)?.error ?? null;
    if (inspError) {
      console.error(`[state hub] inspection count failed: ${inspError}`);
      return rememberStateHub(stateCode, { ...fallback, fetchError: inspError });
    }
    inspCount = inspCounts.reduce((s, n) => s + n.count, 0);

    // Severe deficiencies in last 24 months, chunked the same way
    const cutoffDate = new Date();
    cutoffDate.setMonth(cutoffDate.getMonth() - 24);
    const cutoff = cutoffDate.toISOString().split("T")[0];

    const inspIdArrays = await Promise.all(
      idChunks.map((ids) =>
        supabase
          .from("inspections")
          .select("id")
          .in("facility_id", ids)
          .gte("inspection_date", cutoff)
          .lte("inspection_date", todayIsoDate())
          .then((r) => ({
            ids: r.error ? [] : (r.data ?? []).map((row: { id: string }) => row.id),
            error: r.error?.message ?? null,
          }))
      )
    );
    const inspIdError = inspIdArrays.find((row) => row.error)?.error ?? null;
    if (inspIdError) {
      console.error(`[state hub] inspection id query failed: ${inspIdError}`);
      return rememberStateHub(stateCode, { ...fallback, fetchError: inspIdError });
    }
    const inspIds = inspIdArrays.flatMap((row) => row.ids);

    if (inspIds.length > 0) {
      const inspIdChunks = chunk(inspIds, ID_BATCH);
      const sevCounts = await Promise.all(
        inspIdChunks.map((ids) =>
          supabase
            .from("deficiencies")
            .select("id", { count: "exact", head: true })
            .in("inspection_id", ids)
            .gte("severity", 3)
            .then((r) => ({ count: r.count ?? 0, error: r.error?.message ?? null }))
        )
      );
      const sevError = sevCounts.find((row) => row.error)?.error ?? null;
      if (sevError) {
        console.error(`[state hub] severe citation count failed: ${sevError}`);
        return rememberStateHub(stateCode, { ...fallback, fetchError: sevError });
      }
      sevCount = sevCounts.reduce((s, n) => s + n.count, 0);
    }
  }

  const hourSeed = Math.floor(Date.now() / 3600000);
  const pickedIds = seededShuffle(allIds, hourSeed).slice(0, SAMPLE_CARD_ROTATION_COUNT);

  let gradeCardFacilities: HomeSampleFacility[] = [];
  if (pickedIds.length > 0) {
    const { data: pickedRows, error: pickedError } = await supabase
      .from("facilities")
      .select("id, name, city, state_code, slug, city_slug, license_number, beds, care_category")
      .in("id", pickedIds);
    if (pickedError) {
      console.error(`[state hub] sample homes query failed: ${pickedError.message}`);
      return rememberStateHub(stateCode, { ...fallback, fetchError: pickedError.message });
    }

    const rowById = new Map((pickedRows ?? []).map((r) => [r.id as string, r]));
    const ordered = pickedIds.map((id) => rowById.get(id)).filter((r): r is NonNullable<typeof r> => r != null);

    gradeCardFacilities = (
      await Promise.all(
        ordered.map(async (picked) => {
          const { data: snap } = await supabase.rpc("facility_snapshot", { p_facility_id: picked.id });
          return {
            ...picked,
            care_category: picked.care_category as CareCategory,
            ...comparisonFieldsFromSnapshot(snap),
          } satisfies HomeSampleFacility;
        }),
      )
    ).filter(Boolean);
  }

  const { rows: citySourceRows, error: cityRowError } = await loadPublishableCityRows(supabase, stateCode);
  if (cityRowError) {
    console.error(`[state hub] city rows failed: ${cityRowError}`);
    return rememberStateHub(stateCode, { ...fallback, fetchError: cityRowError });
  }
  const cityMap = cityTallies(citySourceRows, stateCode);

  const counties: CountyRow[] = regionsForState(stateCode)
    .filter((r) => r.kind === "county")
    .map((region) => {
      const slugSet = new Set(region.citySlugs);
      const count = quotedRows(
        citySourceRows.filter((row) => row.city_slug && slugSet.has(row.city_slug)),
        stateCode,
      ).length;
      const citiesWithData = region.citySlugs.filter((s) => cityMap.has(s)).length;
      return { name: region.name, slug: region.slug, count, cities: citiesWithData };
    })
    .filter((c) => cityHubPageExists(c.count));

  const topCities: CityRow[] = Array.from(cityMap.values())
    .sort((a, b) => b.count - a.count)
    .slice(0, 24)
    .map((c) => ({ ...c, stateSlug }));

  const { data: reviewRows } = await supabase
    .from("reviews")
    .select("id, body, rating, reviewer_name, created_at, facility_id")
    .eq("status", "published")
    .order("created_at", { ascending: false })
    .limit(3);

  const sampleReviews: StateHubData["sampleReviews"] = [];
  for (const r of reviewRows ?? []) {
    const { data: fac } = await supabase.from("facilities").select("name, city").eq("id", r.facility_id).single();
    sampleReviews.push({
      id: r.id,
      body: r.body,
      rating: r.rating,
      reviewer_name: r.reviewer_name ?? null,
      facility_name: fac?.name ?? null,
      facility_city: fac?.city ?? null,
      created_at: r.created_at,
    });
  }

  return rememberStateHub(stateCode, {
    stats: { facilities: facilityCount, inspections: inspCount, severeCitations: sevCount, lastRefreshed, firstPublishedAt },
    gradeCardFacilities,
    counties,
    topCities,
    sampleReviews,
  });
}

export function getSeasonAndYear(): { season: string; year: number } {
  const m = new Date().getMonth();
  let season = "Fall";
  if (m < 3) season = "Winter";
  else if (m < 6) season = "Spring";
  else if (m < 9) season = "Summer";
  return { season, year: new Date().getFullYear() };
}
