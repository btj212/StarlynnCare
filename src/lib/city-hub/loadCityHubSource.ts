import { dbCooldownOpen } from "@/lib/cache/failureCooldown";
import { settleLastGood } from "@/lib/cache/lastGood";
import { LruMap } from "@/lib/cache/lruMap";
import { memoizeRequest } from "@/lib/cache/requestMemo";
import {
  belongsOnCityPage,
  paOverrideOrFilter,
  paOverridePageSlugs,
  waOverrideOrFilter,
  waOverridePageSlugs,
} from "@/lib/city-hub/municipality";
import { todayIsoDate } from "@/lib/data/inspectionDates";
import { collectInPages } from "@/lib/data/pageSelect";
import { expandCitySlugs } from "@/lib/redirects/saintCityAliases";
import { resolveListingRegion } from "@/lib/resolveListingRegion";
import type { Region } from "@/lib/regions";
import { tryPublicSupabaseClient } from "@/lib/supabase/server";

/**
 * Columns the city hub renders, plus `updated_at` and `created_at` for the
 * metadata summary. One select serves both callers.
 */
export const HUB_FACILITY_SELECT =
  "id, name, city, street, zip, city_slug, slug, beds, care_category, photo_url, serves_memory_care, memory_care_disclosure_filed, tx_alzheimer_certified, capacity_tier, content, license_type, wa_dementia_care_contract, wa_earc_sdc_contracted, wa_memory_care_certified, wa_dementia_specialty, wa_facility_type, wa_contract_types, mc_program_confirmed, mc_program_source_url, mc_program_quote, mc_review_notes, wa_county, historical_city_slugs, az_mc_subclass, az_license_level, az_memory_care_endorsed, mce_endorsed, mc_designation_type, memory_care_disclosure_source, mn_dementia_care_licensed, il_dementia_program_flag, mo_alzheimer_scu, mo_level_of_care, ca_cdss_client_served, ca_alw_listed_as_of, secure_beds, updated_at, created_at";

export type HubFacilityRow = {
  id: string;
  name: string;
  city: string | null;
  street: string | null;
  zip: string | null;
  city_slug: string;
  slug: string;
  beds: number | null;
  care_category: string;
  photo_url: string | null;
  serves_memory_care: boolean;
  memory_care_disclosure_filed: boolean;
  tx_alzheimer_certified: boolean | null;
  capacity_tier: "small" | "medium" | "large" | "unknown";
  content: unknown;
  license_type: string | null;
  wa_dementia_care_contract: boolean | null;
  wa_earc_sdc_contracted: boolean | null;
  wa_memory_care_certified: boolean | null;
  wa_dementia_specialty: boolean | null;
  wa_facility_type: string | null;
  wa_contract_types?: string[] | null;
  mc_program_confirmed?: boolean | null;
  mc_program_source_url?: string | null;
  mc_program_quote?: string | null;
  mc_review_notes?: string | null;
  wa_county?: string | null;
  historical_city_slugs?: string[] | null;
  az_mc_subclass: boolean | null;
  az_license_level: string | null;
  az_memory_care_endorsed: boolean | null;
  mce_endorsed: boolean | null;
  mc_designation_type: string | null;
  memory_care_disclosure_source: string | null;
  ca_cdss_client_served?: string[] | null;
  /** DHCS Assisted Living Waiver list date; set only for a matched CA home. */
  ca_alw_listed_as_of?: string | null;
  mn_dementia_care_licensed: boolean | null;
  il_dementia_program_flag: boolean | null;
  mo_alzheimer_scu: boolean | null;
  mo_level_of_care: string | null;
  secure_beds: number | null;
  updated_at: string | null;
  created_at: string | null;
};

export type CityHubInspectionRow = {
  id: string;
  facility_id: string;
  inspection_date: string;
  source_agency: string | null;
};

export type CityHubDeficiencyRow = {
  inspection_id: string;
  class: string | null;
  severity: number | null;
  code: string | null;
};

export type CityHubSource =
  | { status: "not_found"; /** True when the lookup was skipped during the database cooldown. */ degraded?: boolean }
  | { status: "unconfigured"; region: Region }
  | {
      status: "ready";
      region: Region;
      /** Set when the facility query failed. The lists below are then empty. */
      facilityError: string | null;
      /**
       * Name-sorted base rows, then PA/WA extras not already present, then
       * the city-page filter. This is the order the hub grid used to build.
       */
      facilitiesPageOrder: HubFacilityRow[];
      /**
       * Id order from the base query, then the same extras. Counts that
       * keep the first of a duplicate pair use this order.
       */
      facilitiesSummaryOrder: HubFacilityRow[];
      /** Pennsylvania or Washington override query failed. Those homes are missing. */
      extraError: string | null;
      inspections: CityHubInspectionRow[];
      inspectionError: string | null;
      deficiencies: CityHubDeficiencyRow[];
      deficiencyError: string | null;
      /**
       * True when any query failed and no earlier complete payload was available.
       * The page calls `connection()` so ISR does not store that render.
       */
      degraded: boolean;
      /** True when a failed read returned the last complete payload instead. */
      servedStale: boolean;
    };

/** A hub count is only trustworthy when every query that feeds it succeeded. */
export function cityHubDegraded(source: {
  facilityError: string | null;
  extraError: string | null;
  inspectionError: string | null;
  deficiencyError: string | null;
}): boolean {
  return (
    source.facilityError != null ||
    source.extraError != null ||
    source.inspectionError != null ||
    source.deficiencyError != null
  );
}

/**
 * A failed extra query used to look like "no override homes". Drop the rows
 * so a partial PostgREST payload cannot be merged into the count.
 */
export function takeExtraFacilityRows(result: {
  data: unknown;
  error: { message: string } | null;
}): { rows: HubFacilityRow[]; error: string | null } {
  if (result.error) return { rows: [], error: result.error.message };
  return { rows: (result.data ?? []) as HubFacilityRow[], error: null };
}

function keepOnHub(row: HubFacilityRow, region: Region): boolean {
  if (region.kind !== "city") return true;
  return belongsOnCityPage(
    {
      stateCode: region.state.code,
      zip: row.zip,
      name: row.name,
      citySlug: row.city_slug,
      county: row.wa_county,
      historicalCitySlugs: row.historical_city_slugs,
    },
    region.slug,
  );
}

type ReadyHub = Extract<CityHubSource, { status: "ready" }>;

function readyHub(
  source: Omit<ReadyHub, "status" | "degraded" | "servedStale">,
): ReadyHub {
  return {
    status: "ready",
    ...source,
    degraded: cityHubDegraded(source),
    servedStale: false,
  };
}

/**
 * Hub payloads include the inspection rows for the region. The cap stays
 * small so a warm instance does not keep hundreds of those lists.
 */
const HUB_LAST_GOOD_CAP = 64;
const hubMemory = new LruMap<string, ReadyHub>(HUB_LAST_GOOD_CAP);

function mergeRows(base: HubFacilityRow[], extras: HubFacilityRow[]): HubFacilityRow[] {
  const seen = new Map<string, HubFacilityRow>();
  for (const row of base) seen.set(row.id, row);
  for (const row of extras) {
    if (!seen.has(row.id)) seen.set(row.id, row);
  }
  return [...seen.values()];
}

async function queryCityHub(stateSlug: string, regionSlug: string): Promise<CityHubSource> {
  const supabase = tryPublicSupabaseClient();
  const resolved = await resolveListingRegion(stateSlug, regionSlug, supabase);
  if (!resolved) return { status: "not_found" };
  const region: Region = {
    ...resolved,
    citySlugs: expandCitySlugs(resolved.state.code, resolved.citySlugs),
  };
  if (!supabase) return { status: "unconfigured", region };

  const pageSize = 1000;
  const base: HubFacilityRow[] = [];
  let facilityError: string | null = null;
  for (let from = 0; ; from += pageSize) {
    const { data, error } = await supabase
      .from("facilities")
      .select(HUB_FACILITY_SELECT)
      .eq("state_code", region.state.code)
      .eq("publishable", true)
      .in("city_slug", region.citySlugs as unknown as string[])
      .order("id")
      .range(from, from + pageSize - 1);
    if (error) {
      facilityError = error.message;
      break;
    }
    const page = (data ?? []) as HubFacilityRow[];
    base.push(...page);
    if (page.length < pageSize) break;
  }

  if (facilityError) {
    console.error("[loadRegionHubSummary] facilities:", facilityError);
    return readyHub({
      region,
      facilityError,
      extraError: null,
      facilitiesPageOrder: [],
      facilitiesSummaryOrder: [],
      inspections: [],
      inspectionError: null,
      deficiencies: [],
      deficiencyError: null,
    });
  }

  const extras: HubFacilityRow[] = [];
  let extraError: string | null = null;
  const isCity = region.kind === "city";
  if (isCity && region.state.code === "PA" && paOverridePageSlugs().includes(region.slug)) {
    const taken = takeExtraFacilityRows(
      await supabase
        .from("facilities")
        .select(HUB_FACILITY_SELECT)
        .eq("state_code", "PA")
        .eq("publishable", true)
        .or(paOverrideOrFilter()),
    );
    if (taken.error) extraError = taken.error;
    else extras.push(...taken.rows);
  }
  if (isCity && region.state.code === "WA" && waOverridePageSlugs().includes(region.slug)) {
    const taken = takeExtraFacilityRows(
      await supabase
        .from("facilities")
        .select(HUB_FACILITY_SELECT)
        .eq("state_code", "WA")
        .eq("publishable", true)
        .or(waOverrideOrFilter()),
    );
    if (taken.error) extraError = taken.error;
    else extras.push(...taken.rows);
  }
  if (extraError) {
    console.error(`[hub] extra facility query failed: ${extraError}`);
    const pageBase = [...base].sort((a, b) => a.name.localeCompare(b.name));
    return readyHub({
      region,
      facilityError: null,
      extraError,
      facilitiesPageOrder: mergeRows(pageBase, []).filter((row) => keepOnHub(row, region)),
      facilitiesSummaryOrder: mergeRows(base, []).filter((row) => keepOnHub(row, region)),
      inspections: [],
      inspectionError: null,
      deficiencies: [],
      deficiencyError: null,
    });
  }

  const pageBase = [...base].sort((a, b) => a.name.localeCompare(b.name));
  const facilitiesPageOrder = mergeRows(pageBase, extras).filter((row) => keepOnHub(row, region));
  const facilitiesSummaryOrder = mergeRows(base, extras).filter((row) => keepOnHub(row, region));

  const inspections: CityHubInspectionRow[] = [];
  const deficiencies: CityHubDeficiencyRow[] = [];
  let inspectionError: string | null = null;
  let deficiencyError: string | null = null;

  if (facilitiesPageOrder.length > 0) {
    const ids = facilitiesPageOrder.map((row) => row.id);
    const today = todayIsoDate();
    const INSP_CHUNK = 150;
    for (let ci = 0; ci < ids.length; ci += INSP_CHUNK) {
      const chunk = ids.slice(ci, ci + INSP_CHUNK);
      const inspPage = await collectInPages<CityHubInspectionRow>((from, to) =>
        supabase
          .from("inspections")
          .select("id, facility_id, inspection_date, source_agency")
          .in("facility_id", chunk)
          .lte("inspection_date", today)
          .order("id", { ascending: true })
          .range(from, to),
      );
      if (inspPage.error) {
        console.error("[hub] inspections chunk failed:", inspPage.error);
        console.error("[loadRegionHubSummary] inspections:", inspPage.error);
        inspectionError = inspPage.error;
        break;
      }
      inspections.push(...inspPage.rows);
    }

    const inspIds = inspections.map((row) => row.id);
    const DEF_CHUNK = 150;
    for (let ci = 0; ci < inspIds.length; ci += DEF_CHUNK) {
      const chunk = inspIds.slice(ci, ci + DEF_CHUNK);
      const defPage = await collectInPages<CityHubDeficiencyRow>((from, to) =>
        supabase
          .from("deficiencies")
          .select("inspection_id, class, severity, code")
          .in("inspection_id", chunk)
          .order("id", { ascending: true })
          .range(from, to),
      );
      if (defPage.error) {
        console.error("[hub] deficiencies chunk query failed:", defPage.error, {
          ci,
          chunkLen: chunk.length,
        });
        console.error("[loadRegionHubSummary] deficiencies:", defPage.error);
        deficiencyError = defPage.error;
        break;
      }
      deficiencies.push(...defPage.rows);
    }
  }

  return readyHub({
    region,
    facilityError: null,
    extraError,
    facilitiesPageOrder,
    facilitiesSummaryOrder,
    inspections,
    inspectionError,
    deficiencies,
    deficiencyError,
  });
}

function hubKey(stateSlug: string, regionSlug: string): string {
  return `${stateSlug}\n${regionSlug}`;
}

function cooldownHub(region: Region): ReadyHub {
  return readyHub({
    region,
    facilityError: "database cooldown",
    extraError: null,
    facilitiesPageOrder: [],
    facilitiesSummaryOrder: [],
    inspections: [],
    inspectionError: null,
    deficiencies: [],
    deficiencyError: null,
  });
}

async function loadCityHubOnce(stateSlug: string, regionSlug: string): Promise<CityHubSource> {
  const now = Date.now();
  const key = hubKey(stateSlug, regionSlug);
  if (dbCooldownOpen(now)) {
    const cached = hubMemory.get(key);
    if (cached) return { ...cached, servedStale: true, degraded: false };
    const region = await resolveListingRegion(stateSlug, regionSlug, null);
    if (!region) return { status: "not_found", degraded: true };
    return cooldownHub(region);
  }

  const fresh = await queryCityHub(stateSlug, regionSlug);
  if (fresh.status !== "ready") return fresh;

  const good = !fresh.degraded;
  const settled = settleLastGood({
    key,
    value: good ? fresh : { ...fresh, degraded: true, servedStale: false },
    good,
    store: hubMemory,
    now,
  });
  if (settled.servedStale) return { ...settled.value, servedStale: true, degraded: false };
  return settled.value;
}

/** One hub read per request. Both arguments are URL slugs, so the memo hits. */
export const loadCityHubSource = memoizeRequest(loadCityHubOnce);
