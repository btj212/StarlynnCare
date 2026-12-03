import type { SupabaseClient } from "@supabase/supabase-js";
import type { Region } from "@/lib/regions";
import { listedInMemoryCareGroup } from "@/lib/city-hub/careSetting";
import { quoteHomesOnPage } from "@/lib/city-hub/dedupe";
import { facilityListedInSitemap } from "@/lib/seo/indexability";
import { todayIsoDate } from "@/lib/data/inspectionDates";
import { collectInPages } from "@/lib/data/pageSelect";
import { isCountableCitation } from "@/lib/facility/countableCitation";
import {
  belongsOnCityPage,
  paOverrideOrFilter,
  paOverridePageSlugs,
  waOverrideOrFilter,
  waOverridePageSlugs,
} from "@/lib/city-hub/municipality";

/**
 * Exact publishable facility count for a listing region (matches hub page query).
 */
export async function countPublishableFacilitiesInRegion(
  supabase: SupabaseClient,
  region: Region,
): Promise<number> {
  const { count, error } = await supabase
    .from("facilities")
    .select("*", { count: "exact", head: true })
    .eq("state_code", region.state.code)
    .eq("publishable", true)
    .in("city_slug", region.citySlugs as unknown as string[]);

  if (error) {
    console.error("[regionsHubCount]", error.message);
    return -1;
  }
  return count ?? 0;
}

/**
 * Lightweight summary used by `generateMetadata` on the city/county hub. Returns
 * the three numbers that feed the data-driven SERP snippet:
 *   - totalCount: publishable facilities in the region
 *   - withDeficiency: of the listed homes, how many have ≥1 countable citation
 *   - findingsDate: ISO yyyy-mm-dd of the most recent `facilities.updated_at`
 *
 * Inspection IDs are batched in chunks of 150 to stay under PostgREST URL limits
 * (same chunking convention as the hub render).
 */
type HubRow = {
  id: string;
  updated_at: string | null;
  created_at: string | null;
  beds: number | null;
  name?: string;
  zip?: string | null;
  city_slug?: string;
  mn_dementia_care_licensed?: boolean | null;
  serves_memory_care?: boolean | null;
  memory_care_disclosure_filed?: boolean | null;
  tx_alzheimer_certified?: boolean | null;
  az_license_level?: string | null;
  wa_county?: string | null;
  historical_city_slugs?: string[] | null;
};

export async function loadRegionHubSummary(
  supabase: SupabaseClient,
  region: Region,
): Promise<{
  totalCount: number;
  withDeficiency: number;
  findingsDate: string | null;
  firstPublishedAt: string | null;
  /**
   * Homes listed on the hub. This matches the page headline. A failed
   * record check leaves this equal to totalCount.
   */
  indexableFacilityCount: number;
  /** Minnesota ALDC licenses among listed homes. */
  dementiaLicenseCount: number;
  /** Homes in the memory-care list. Titles that name memory care use this count. */
  memoryCareCount: number;
  /** Of those homes, how many have at least one countable citation. */
  memoryCareWithCitation: number;
  /** Set when the facilities query failed — callers must not treat this as an empty hub. */
  fetchError: string | null;
}> {
  const pageSize = 1000;
  const facRows: HubRow[] = [];
  let facErr: { message: string } | null = null;
  for (let from = 0; ; from += pageSize) {
    const { data, error } = await supabase
      .from("facilities")
      .select("id, updated_at, created_at, beds, name, zip, city_slug, mn_dementia_care_licensed, serves_memory_care, memory_care_disclosure_filed, tx_alzheimer_certified, az_license_level, wa_county, historical_city_slugs")
      .eq("state_code", region.state.code)
      .eq("publishable", true)
      .in("city_slug", region.citySlugs as unknown as string[])
      .order("id")
      .range(from, from + pageSize - 1);
    if (error) {
      facErr = error;
      break;
    }
    const page = (data ?? []) as HubRow[];
    facRows.push(...page);
    if (page.length < pageSize) break;
  }

  if (facErr) {
    console.error("[loadRegionHubSummary] facilities:", facErr.message);
    return {
      totalCount: 0,
      withDeficiency: 0,
      findingsDate: null,
      firstPublishedAt: null,
      indexableFacilityCount: 0,
      dementiaLicenseCount: 0,
      memoryCareCount: 0,
      memoryCareWithCitation: 0,
      fetchError: facErr.message,
    };
  }

  const byId = new Map<string, HubRow>();
  for (const row of (facRows ?? []) as HubRow[]) byId.set(row.id, row);

  if (
    region.kind === "city" &&
    region.state.code === "PA" &&
    paOverridePageSlugs().includes(region.slug)
  ) {
    const { data: extraRows } = await supabase
      .from("facilities")
      .select("id, updated_at, created_at, beds, name, zip, city_slug, mn_dementia_care_licensed, serves_memory_care, memory_care_disclosure_filed, tx_alzheimer_certified, az_license_level, wa_county, historical_city_slugs")
      .eq("state_code", "PA")
      .eq("publishable", true)
      .or(paOverrideOrFilter());
    for (const row of (extraRows ?? []) as HubRow[]) {
      if (!byId.has(row.id)) byId.set(row.id, row);
    }
  }

  if (
    region.kind === "city" &&
    region.state.code === "WA" &&
    waOverridePageSlugs().includes(region.slug)
  ) {
    const { data: extraRows } = await supabase
      .from("facilities")
      .select("id, updated_at, created_at, beds, name, zip, city_slug, mn_dementia_care_licensed, serves_memory_care, memory_care_disclosure_filed, tx_alzheimer_certified, az_license_level, wa_county, historical_city_slugs")
      .eq("state_code", "WA")
      .eq("publishable", true)
      .or(waOverrideOrFilter());
    for (const row of (extraRows ?? []) as HubRow[]) {
      if (!byId.has(row.id)) byId.set(row.id, row);
    }
  }

  const mergedRows = [...byId.values()].filter((row) => {
    if (region.kind !== "city") return true;
    if (region.state.code !== "PA" && region.state.code !== "WA") return true;
    return belongsOnCityPage(
      {
        stateCode: region.state.code,
        zip: row.zip ?? null,
        name: row.name ?? "",
        citySlug: row.city_slug ?? region.slug,
        county: row.wa_county,
        historicalCitySlugs: row.historical_city_slugs,
      },
      region.slug,
    );
  });
  const facilityIds = mergedRows.map((r) => r.id);
  const totalCount = facilityIds.length;

  let mostRecent: number = 0;
  let earliest: number = Infinity;
  for (const r of mergedRows) {
    const ts = r.updated_at;
    if (ts) {
      const t = new Date(ts).getTime();
      if (t > mostRecent) mostRecent = t;
    }
    const ca = r.created_at;
    if (ca) {
      const t = new Date(ca).getTime();
      if (t < earliest) earliest = t;
    }
  }
  const findingsDate =
    mostRecent > 0 ? new Date(mostRecent).toISOString().split("T")[0] : null;
  const firstPublishedAt =
    earliest < Infinity ? new Date(earliest).toISOString() : null;

  if (totalCount === 0) {
    return {
      totalCount: 0,
      withDeficiency: 0,
      findingsDate,
      firstPublishedAt,
      indexableFacilityCount: 0,
      dementiaLicenseCount: 0,
      memoryCareCount: 0,
      memoryCareWithCitation: 0,
      fetchError: null,
    };
  }

  // Chunk to avoid URL-length limits and PostgREST's 1000-row default cap.
  const INSP_CHUNK = 150;
  const inspFacMap = new Map<string, string>();
  const inspCountByFac = new Map<string, number>();
  let recordCheckIncomplete = false;
  for (let ci = 0; ci < facilityIds.length; ci += INSP_CHUNK) {
    const chunk = facilityIds.slice(ci, ci + INSP_CHUNK);
    const inspPage = await collectInPages<{ id: string; facility_id: string }>((from, to) =>
      supabase
        .from("inspections")
        .select("id, facility_id")
        .in("facility_id", chunk)
        .lte("inspection_date", todayIsoDate())
        .order("id", { ascending: true })
        .range(from, to),
    );
    if (inspPage.error) {
      console.error("[loadRegionHubSummary] inspections:", inspPage.error);
      recordCheckIncomplete = true;
      break;
    }
    for (const i of inspPage.rows) {
      inspFacMap.set(i.id, i.facility_id);
      inspCountByFac.set(i.facility_id, (inspCountByFac.get(i.facility_id) ?? 0) + 1);
    }
  }
  const inspIds = [...inspFacMap.keys()];

  // Raw rows decide listing. isCountableCitation is only the displayed
  // "has a citation" count. A home whose rows are all headers stays listed.
  const facilitiesWithAnyDef = new Set<string>();
  const facilitiesWithCountableDef = new Set<string>();
  const citByFac = new Map<string, number>();
  const CHUNK = 150;
  for (let ci = 0; ci < inspIds.length; ci += CHUNK) {
    const chunk = inspIds.slice(ci, ci + CHUNK);
    const defPage = await collectInPages<{ inspection_id: string; code: string | null }>((from, to) =>
      supabase
        .from("deficiencies")
        .select("inspection_id, code")
        .in("inspection_id", chunk)
        .order("id", { ascending: true })
        .range(from, to),
    );
    if (defPage.error) {
      console.error("[loadRegionHubSummary] deficiencies:", defPage.error);
      recordCheckIncomplete = true;
      break;
    }
    for (const d of defPage.rows) {
      const fid = inspFacMap.get(d.inspection_id);
      if (fid) {
        facilitiesWithAnyDef.add(fid);
        citByFac.set(fid, (citByFac.get(fid) ?? 0) + 1);
        if (isCountableCitation(d.code)) facilitiesWithCountableDef.add(fid);
      }
    }
  }

  const listedRows = recordCheckIncomplete
    ? mergedRows
    : mergedRows.filter((row) => {
        return facilityListedInSitemap({
          stateCode: region.state.code,
          beds: row.beds,
          deficiencyCount: facilitiesWithAnyDef.has(row.id) ? 1 : 0,
          inspectionCount: inspCountByFac.get(row.id) ?? 0,
        });
      });
  const quotedRows = quoteHomesOnPage(
    listedRows.map((row) => ({
      ...row,
      name: row.name ?? "",
      inspections: inspCountByFac.get(row.id) ?? 0,
      total_citations: citByFac.get(row.id) ?? 0,
    })),
    region.state.code,
  );
  const indexableFacilityCount = quotedRows.length;
  const listedIds = new Set(quotedRows.map((row) => row.id));
  const withDeficiencyListed = [...facilitiesWithCountableDef].filter((id) => listedIds.has(id)).length;
  const dementiaLicenseCount = quotedRows.filter((row) => row.mn_dementia_care_licensed).length;
  const memoryCareRows = quotedRows.filter((row) =>
    listedInMemoryCareGroup({
      stateSlug: region.state.slug,
      servesMemoryCare: row.serves_memory_care === true,
      memoryCareDisclosureFiled: row.memory_care_disclosure_filed === true,
      txAlzheimerCertified: row.tx_alzheimer_certified,
      azLicenseLevel: row.az_license_level,
    }),
  );
  const memoryCareCount = memoryCareRows.length;
  const memoryCareWithCitation = memoryCareRows.filter((row) =>
    facilitiesWithCountableDef.has(row.id),
  ).length;

  return {
    totalCount,
    withDeficiency: withDeficiencyListed,
    findingsDate,
    firstPublishedAt,
    indexableFacilityCount,
    dementiaLicenseCount,
    memoryCareCount,
    memoryCareWithCitation,
    fetchError: null,
  };
}
