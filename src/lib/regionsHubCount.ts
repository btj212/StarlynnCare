import type { SupabaseClient } from "@supabase/supabase-js";
import type { Region } from "@/lib/regions";
import { listedInMemoryCareGroup } from "@/lib/city-hub/careSetting";
import { loadCityHubSource, type CityHubSource } from "@/lib/city-hub/loadCityHubSource";
import { quoteHomesOnPage } from "@/lib/city-hub/dedupe";
import { facilityListedInSitemap } from "@/lib/seo/indexability";
import { isCountableCitation } from "@/lib/facility/countableCitation";
import { isHiddenOrAttachedRow, orHomeWithholdsCitationClaims } from "@/lib/facility/orHold";

/**
 * Exact publishable facility count for a listing region (matches hub page query).
 */
export async function countPublishableFacilitiesInRegion(
  supabase: SupabaseClient,
  region: Region,
): Promise<number> {
  const { count, error } = await supabase
    .from("facilities")
    .select("id", { count: "exact", head: true })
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
 * the numbers that feed the data-driven SERP snippet:
 *   - totalCount: publishable facilities in the region
 *   - withDeficiency: of the listed homes, how many have ≥1 countable citation
 *   - findingsDate: ISO yyyy-mm-dd of the most recent `facilities.updated_at`
 *
 * The rows come from `loadCityHubSource`, which the hub page also calls, so
 * metadata and the page share one facility, inspection, and deficiency read.
 */
export type RegionHubSummary = {
  totalCount: number;
  /** Null when Oregon citation claims are withheld. Not a zero. */
  withDeficiency: number | null;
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
  /** Ids of the homes in that memory-care count, in hub order. The memory care list page lists these. */
  memoryCareIds: string[];
  /** Of those homes, how many have at least one countable citation. Null when Oregon claims are withheld. */
  memoryCareWithCitation: number | null;
  /** Set when the facilities query failed — callers must not treat this as an empty hub. */
  fetchError: string | null;
};

function emptySummary(fetchError: string | null): RegionHubSummary {
  return {
    totalCount: 0,
    withDeficiency: 0,
    findingsDate: null,
    firstPublishedAt: null,
    indexableFacilityCount: 0,
    dementiaLicenseCount: 0,
    memoryCareCount: 0,
    memoryCareIds: [],
    memoryCareWithCitation: 0,
    fetchError,
  };
}

export function summarizeCityHubSource(source: CityHubSource): RegionHubSummary {
  if (source.status !== "ready") return emptySummary(null);
  if (source.facilityError || source.extraError) {
    return emptySummary(source.facilityError || source.extraError);
  }

  const region = source.region;
  const mergedRows = source.facilitiesSummaryOrder;
  const facilityIds = mergedRows.map((row) => row.id);
  const totalCount = facilityIds.length;

  let mostRecent = 0;
  let earliest = Infinity;
  for (const row of mergedRows) {
    const ts = row.updated_at;
    if (ts) {
      const t = new Date(ts).getTime();
      if (t > mostRecent) mostRecent = t;
    }
    const ca = row.created_at;
    if (ca) {
      const t = new Date(ca).getTime();
      if (t < earliest) earliest = t;
    }
  }
  const findingsDate = mostRecent > 0 ? new Date(mostRecent).toISOString().split("T")[0] : null;
  const firstPublishedAt = earliest < Infinity ? new Date(earliest).toISOString() : null;

  if (totalCount === 0) {
    return {
      ...emptySummary(null),
      findingsDate,
      firstPublishedAt,
    };
  }

  const recordCheckIncomplete = source.inspectionError != null || source.deficiencyError != null;
  const inspFacMap = new Map<string, string>();
  const inspCountByFac = new Map<string, number>();
  for (const inspection of source.inspections) {
    inspFacMap.set(inspection.id, inspection.facility_id);
    inspCountByFac.set(
      inspection.facility_id,
      (inspCountByFac.get(inspection.facility_id) ?? 0) + 1,
    );
  }

  // Raw rows decide listing. isCountableCitation is only the displayed
  // "has a citation" count. A home whose rows are all headers stays listed.
  const facilitiesWithAnyDef = new Set<string>();
  const facilitiesWithCountableDef = new Set<string>();
  const citByFac = new Map<string, number>();
  for (const deficiency of source.deficiencies) {
    const fid = inspFacMap.get(deficiency.inspection_id);
    if (!fid) continue;
    facilitiesWithAnyDef.add(fid);
    if (isHiddenOrAttachedRow(region.state.code, deficiency.code)) continue;
    citByFac.set(fid, (citByFac.get(fid) ?? 0) + 1);
    if (isCountableCitation(deficiency.code)) facilitiesWithCountableDef.add(fid);
  }

  const listedRows = recordCheckIncomplete
    ? mergedRows
    : mergedRows.filter((row) =>
        facilityListedInSitemap({
          stateCode: region.state.code,
          beds: row.beds,
          deficiencyCount: facilitiesWithAnyDef.has(row.id) ? 1 : 0,
          inspectionCount: inspCountByFac.get(row.id) ?? 0,
        }),
      );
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

  const claimsWithheld = orHomeWithholdsCitationClaims({ state: region.state.code });
  return {
    totalCount,
    withDeficiency: claimsWithheld ? null : withDeficiencyListed,
    findingsDate,
    firstPublishedAt,
    indexableFacilityCount,
    dementiaLicenseCount,
    memoryCareCount,
    memoryCareIds: memoryCareRows.map((row) => row.id),
    memoryCareWithCitation: claimsWithheld ? null : memoryCareWithCitation,
    fetchError: null,
  };
}

export async function loadRegionHubSummary(
  _supabase: SupabaseClient,
  region: Region,
): Promise<RegionHubSummary> {
  const source = await loadCityHubSource(region.state.slug, region.slug);
  return summarizeCityHubSource(source);
}
