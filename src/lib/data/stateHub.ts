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
import { canonicalCitySlug, citySlugGroup } from "@/lib/redirects/saintCityAliases";
import { displayCityName } from "@/lib/resolveListingRegion";
import { todayIsoDate } from "@/lib/data/inspectionDates";
import { POSTGREST_PAGE } from "@/lib/data/pageSelect";
import { stateRecordDates, type StateRecordDates, type VisitDateRow } from "@/lib/data/stateRecordDates";
import { isNursingHome } from "@/lib/facility/productionAllowList";

/** §02 rotates through this many publishable facilities. The state page is stored for six hours, so this set changes with that window. */
export const SAMPLE_CARD_ROTATION_COUNT = 10;

/**
 * One window for both state-hub headlines. Inspections and severe
 * deficiencies use these same two dates, so the labels cannot drift.
 * `cutoff` is 24 calendar months before `now`; `today` is that instant's UTC date.
 */
export function headlineLookbackWindow(now: Date): { cutoff: string; today: string } {
  const today = todayIsoDate(now);
  const cutoffDate = new Date(now.getTime());
  cutoffDate.setMonth(cutoffDate.getMonth() - 24);
  return { cutoff: cutoffDate.toISOString().slice(0, 10), today };
}

type PublishableCityRow = {
  id: string;
  name: string | null;
  zip: string | null;
  city: string | null;
  city_slug: string | null;
  capacity_tier: string | null;
  license_type: string | null;
  facility_type: string | null;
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
      .select("id, name, zip, city, city_slug, capacity_tier, license_type, facility_type")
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

function countNursingHomes(rows: PublishableCityRow[], stateCode: string): number {
  return rows.filter((row) =>
    isNursingHome({ stateCode, licenseType: row.license_type, facilityType: row.facility_type }),
  ).length;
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
    const slug = row.city_slug ? canonicalCitySlug(stateCode, row.city_slug) : "";
    if (!slug) continue;
    const list = bySlug.get(slug);
    if (list) list.push(row);
    else bySlug.set(slug, [row]);
  }

  const cityMap = new Map<string, { name: string; slug: string; count: number }>();
  for (const [slug, list] of bySlug) {
    const quoted = quotedRows(list, stateCode);
    if (!cityHubPageExists(quoted.length)) continue;
    const name =
      displayCityName(quoted.find((row) => row.city?.trim())?.city, slug) || slug;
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
    /** Newest facility row's updated_at. A listing date, not a date on the state's record. */
    lastRefreshed: string | null;
    firstPublishedAt: string | null;
    /** Published nursing homes, already inside `facilities`. */
    nursingHomes?: number;
    /** Newest visit and last load, by source, from the visits in the headline window. */
    recordDates?: StateRecordDates | null;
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

type HeadlineClient = NonNullable<ReturnType<typeof tryPublicSupabaseClient>>;

/** PostgREST `.in()` lists stay short enough for the request URL. */
const HEADLINE_ID_CHUNK = 200;

export type StateHeadlineCounts = {
  facilityIds: string[];
  facilities: number;
  inspections: number;
  severeCitations: number;
  /** The visits behind `inspections`, for the newest visit and last-added dates. */
  visits: VisitDateRow[];
  /**
   * A page or a chunk failed. The numbers above are not a total:
   * callers must not add a successful chunk to a failed one.
   */
  error: string | null;
};

function chunkList<T>(arr: T[], size: number): T[][] {
  const out: T[][] = [];
  for (let i = 0; i < arr.length; i += size) out.push(arr.slice(i, i + size));
  return out;
}

/**
 * Every publishable id in the state. An unpaged select stops at PostgREST's
 * 1,000-row cap, which is why a California headline counted about 1,000 homes.
 * A failed page returns no ids, so a short page is not treated as the full set.
 */
export async function pagePublishableFacilityIds(
  supabase: HeadlineClient,
  stateCode: string,
): Promise<{ ids: string[]; error: string | null }> {
  const ids: string[] = [];
  for (let from = 0; ; from += POSTGREST_PAGE) {
    const { data, error } = await supabase
      .from("facilities")
      .select("id")
      .eq("state_code", stateCode)
      .eq("publishable", true)
      .order("id", { ascending: true })
      .range(from, from + POSTGREST_PAGE - 1);
    if (error) return { ids: [], error: error.message };
    const page = ((data ?? []) as Array<{ id: string }>).map((row) => row.id);
    ids.push(...page);
    if (page.length < POSTGREST_PAGE) return { ids, error: null };
  }
}

async function pageWindowVisits(
  supabase: HeadlineClient,
  facilityIds: string[],
  cutoff: string,
  today: string,
): Promise<{ visits: VisitDateRow[]; error: string | null }> {
  const visits: VisitDateRow[] = [];
  for (let from = 0; ; from += POSTGREST_PAGE) {
    const { data, error } = await supabase
      .from("inspections")
      .select("id, inspection_date, created_at, source_agency")
      .in("facility_id", facilityIds)
      .gte("inspection_date", cutoff)
      .lte("inspection_date", today)
      .order("id", { ascending: true })
      .range(from, from + POSTGREST_PAGE - 1);
    if (error) return { visits: [], error: error.message };
    const page = (data ?? []) as VisitDateRow[];
    visits.push(...page);
    if (page.length < POSTGREST_PAGE) return { visits, error: null };
  }
}

/**
 * Headline inspection and severe-deficiency totals for one state.
 *
 * Inspections are visits on publishable homes inside `headlineLookbackWindow`.
 * Severe is a deficiency with `severity >= 3` on a visit in that same window.
 * Both counts page past the 1,000-row cap. A failed chunk sets `error` and
 * does not return a partial sum.
 */
export async function loadStateHeadlineCounts(
  supabase: HeadlineClient,
  stateCode: string,
  now: Date = new Date(),
): Promise<StateHeadlineCounts> {
  const blank: StateHeadlineCounts = {
    facilityIds: [],
    facilities: 0,
    inspections: 0,
    severeCitations: 0,
    visits: [],
    error: null,
  };

  const facRes = await supabase
    .from("facilities")
    .select("id", { count: "exact", head: true })
    .eq("publishable", true)
    .eq("state_code", stateCode);
  if (facRes.error) return { ...blank, error: facRes.error.message };
  const facilities = facRes.count ?? 0;

  const idPage = await pagePublishableFacilityIds(supabase, stateCode);
  if (idPage.error) return { ...blank, facilities, error: idPage.error };
  const facilityIds = idPage.ids;
  if (facilityIds.length === 0) return { ...blank, facilities };

  const { cutoff, today } = headlineLookbackWindow(now);
  const chunks = chunkList(facilityIds, HEADLINE_ID_CHUNK);
  const inspCounts = await Promise.all(
    chunks.map(async (ids) => {
      const row = await supabase
        .from("inspections")
        .select("id", { count: "exact", head: true })
        .in("facility_id", ids)
        .gte("inspection_date", cutoff)
        .lte("inspection_date", today);
      return { count: row.count ?? 0, error: row.error?.message ?? null };
    }),
  );
  const inspError = inspCounts.find((row) => row.error)?.error ?? null;
  if (inspError) return { ...blank, facilities, error: inspError };
  const inspections = inspCounts.reduce((sum, row) => sum + row.count, 0);

  const windowPages = await Promise.all(
    chunks.map((ids) => pageWindowVisits(supabase, ids, cutoff, today)),
  );
  const windowError = windowPages.find((row) => row.error)?.error ?? null;
  if (windowError) return { ...blank, facilities, error: windowError };
  const visits = windowPages.flatMap((row) => row.visits);
  const windowIds = visits.map((row) => row.id);
  if (windowIds.length === 0) {
    return { facilityIds, facilities, inspections, severeCitations: 0, visits, error: null };
  }

  const sevCounts = await Promise.all(
    chunkList(windowIds, HEADLINE_ID_CHUNK).map(async (ids) => {
      const row = await supabase
        .from("deficiencies")
        .select("id", { count: "exact", head: true })
        .in("inspection_id", ids)
        .gte("severity", 3);
      return { count: row.count ?? 0, error: row.error?.message ?? null };
    }),
  );
  const sevError = sevCounts.find((row) => row.error)?.error ?? null;
  if (sevError) return { ...blank, facilities, error: sevError };
  const severeCitations = sevCounts.reduce((sum, row) => sum + row.count, 0);
  return { facilityIds, facilities, inspections, severeCitations, visits, error: null };
}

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

  const idPage = await pagePublishableFacilityIds(supabase, "CA");
  if (idPage.error) {
    console.error(`[state hub] facility id query failed: ${idPage.error}`);
    return rememberStateHub("CA", { ...fallback, fetchError: idPage.error });
  }

  const allIds = idPage.ids;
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
            ...comparisonFieldsFromSnapshot(snap, picked.beds as number | null, picked.state_code as string),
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
      const slugSet = new Set(region.citySlugs.flatMap((s) => citySlugGroup("CA", s)));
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
    .select("id, overall_summary, rating, reviewer_name, created_at, facility_id")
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
      body: r.overall_summary ?? "",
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

  const [headline, refreshRes, firstRes] = await Promise.all([
    loadStateHeadlineCounts(supabase, stateCode),
    supabase.from("facilities").select("updated_at").eq("publishable", true).eq("state_code", stateCode).order("updated_at", { ascending: false }).limit(1).maybeSingle(),
    supabase.from("facilities").select("created_at").eq("publishable", true).eq("state_code", stateCode).order("created_at", { ascending: true }).limit(1).maybeSingle(),
  ]);

  const countError =
    headline.error ??
    refreshRes.error?.message ??
    firstRes.error?.message ??
    null;
  if (countError) {
    console.error(`[state hub] count query failed: ${countError}`);
    return rememberStateHub(stateCode, { ...fallback, fetchError: countError });
  }

  const recordDates = await stateRecordDates(supabase, stateCode, headline.visits);
  const facilityCount = headline.facilities;
  const inspCount = headline.inspections;
  const sevCount = headline.severeCitations;
  const lastUpdated = refreshRes.data?.updated_at as string | null;
  const lastRefreshed = lastUpdated ? new Date(lastUpdated).toISOString().split("T")[0] : null;
  const firstCreated = firstRes.data?.created_at as string | null;
  const firstPublishedAt = firstCreated ? new Date(firstCreated).toISOString() : null;
  const allIds = headline.facilityIds;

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
            ...comparisonFieldsFromSnapshot(snap, picked.beds as number | null, picked.state_code as string),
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
      const slugSet = new Set(region.citySlugs.flatMap((s) => citySlugGroup(stateCode, s)));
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
    .select("id, overall_summary, rating, reviewer_name, created_at, facility_id")
    .eq("status", "published")
    .order("created_at", { ascending: false })
    .limit(3);

  const sampleReviews: StateHubData["sampleReviews"] = [];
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

  return rememberStateHub(stateCode, {
    stats: {
      facilities: facilityCount,
      inspections: inspCount,
      severeCitations: sevCount,
      lastRefreshed,
      firstPublishedAt,
      nursingHomes: countNursingHomes(citySourceRows, stateCode),
      recordDates,
    },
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
