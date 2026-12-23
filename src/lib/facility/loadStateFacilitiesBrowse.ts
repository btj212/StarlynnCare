import { cache } from "react";
import { unstable_cache } from "next/cache";
import { canonicalCitySlug } from "@/lib/redirects/saintCityAliases";
import { tryPublicSupabaseClient } from "@/lib/supabase/server";
import type { ListFacility } from "@/components/facility/FacilityListClient";
import type { CareCategory } from "@/lib/types";
import { contentAliasFields } from "@/lib/facility/aliases";
import { collectInPages } from "@/lib/data/pageSelect";
import { cooldownOpenNow } from "@/lib/cache/failureCooldown";
import { settleLastGoodNow } from "@/lib/cache/lastGood";
import { LruMap } from "@/lib/cache/lruMap";
import { browseCitationCountsUnavailable } from "@/lib/facility/recordAvailability";

const stateFacilitiesMemory = new LruMap<string, ListFacility[]>(32);

/** Six hours. Matches the former ISR window on `/{state}/facilities`. */
export const STATE_BROWSE_REVALIDATE_SECONDS = 21600;

export type StateBrowseLoad = {
  facilities: ListFacility[];
  fetchError: string | null;
  citationCountsUnavailable: boolean;
  /** Failed read with nothing cached. The page calls connection() and is noindex. */
  skipStore: boolean;
};

/**
 * Every publishable home in a state, with inspection and citation counts, for
 * the state browse page and the state memory care page. A failed read serves
 * the last good list when there is one; otherwise `skipStore` is set and the
 * page renders dynamically and noindex.
 */
async function loadStateFacilitiesBrowseFresh(
  stateCode: string,
): Promise<StateBrowseLoad> {
  const supabase = tryPublicSupabaseClient();
  let facilities: ListFacility[] = [];
  let fetchError: string | null = null;
  let countsIncomplete = false;
  let servedStale = false;
  let degradedSettle = false;

  if (!supabase) {
    fetchError = "Supabase is not configured.";
  } else if (cooldownOpenNow()) {
    const cached = stateFacilitiesMemory.get(stateCode);
    if (cached) facilities = cached;
    else fetchError = "The facility list could not be loaded.";
  } else {
    const facilityPage = await collectInPages<{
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
      az_license_level: string | null;
      license_type: string | null;
    }>((from, to) =>
      supabase
        .from("facilities")
        .select(
          "id, name, city, street, zip, city_slug, slug, beds, care_category, photo_url, serves_memory_care, memory_care_disclosure_filed, tx_alzheimer_certified, capacity_tier, content, az_license_level, license_type",
        )
        .eq("state_code", stateCode)
        .eq("publishable", true)
        .order("name", { ascending: true })
        .order("id", { ascending: true })
        .range(from, to),
    );
    const rawFacilities = facilityPage.rows;
    const error = facilityPage.error ? { message: facilityPage.error } : null;

    if (error) {
      fetchError = error.message;
    } else {
      const raw = (rawFacilities ?? []) as Array<{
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
        az_license_level: string | null;
        license_type: string | null;
      }>;

      if (raw.length > 0) {
        // One query for every home's counts (migration 0100). The batched
        // inspection/deficiency reads it replaces took ~450 sequential
        // requests for California and hit the 60 s limit.
        const countPage = await collectInPages<{
          facility_id: string;
          inspections: number;
          total_citations: number;
          serious_citations: number;
        }>((from, to) =>
          supabase
            .rpc("state_browse_counts", { p_state_code: stateCode })
            .order("facility_id", { ascending: true })
            .range(from, to),
        );
        if (countPage.error) {
          console.error("[facilities] state_browse_counts failed:", countPage.error);
          countsIncomplete = true;
        }

        const inspCountByFac = new Map<string, number>();
        const totalCitByFac = new Map<string, number>();
        const seriousCitByFac = new Map<string, number>();
        for (const row of countPage.rows) {
          inspCountByFac.set(row.facility_id, row.inspections);
          totalCitByFac.set(row.facility_id, row.total_citations);
          seriousCitByFac.set(row.facility_id, row.serious_citations);
        }

        facilities = raw.map((f) => ({
          id: f.id,
          name: f.name,
          city: f.city,
          street: f.street,
          zip: f.zip,
          city_slug: canonicalCitySlug(stateCode, f.city_slug),
          slug: f.slug,
          beds: f.beds,
          care_category: f.care_category as CareCategory,
          photo_url: f.photo_url,
          serves_memory_care: f.serves_memory_care,
          memory_care_disclosure_filed: f.memory_care_disclosure_filed,
          tx_alzheimer_certified: f.tx_alzheimer_certified ?? undefined,
          capacity_tier: f.capacity_tier,
          inspections: inspCountByFac.get(f.id) ?? 0,
          serious_citations: seriousCitByFac.get(f.id) ?? 0,
          total_citations: totalCitByFac.get(f.id) ?? 0,
          az_license_level: f.az_license_level,
          license_type: f.license_type,
          ...contentAliasFields(f.content),
        }));
      }
    }
    const good = fetchError == null && !countsIncomplete;
    const settled = settleLastGoodNow({
      key: stateCode,
      value: facilities,
      good,
      store: stateFacilitiesMemory,
    });
    if (settled.servedStale) {
      facilities = settled.value;
      fetchError = null;
      servedStale = true;
    } else if (settled.degraded) {
      degradedSettle = true;
    }
  }

  const skipStore = degradedSettle || (fetchError != null && cooldownOpenNow());
  return {
    facilities,
    fetchError,
    citationCountsUnavailable: browseCitationCountsUnavailable(countsIncomplete, servedStale),
    skipStore,
  };
}

function stateBrowseLoadIsCacheable(load: StateBrowseLoad): boolean {
  return load.fetchError == null && !load.skipStore && !load.citationCountsUnavailable;
}

/**
 * Persistent Next data cache keyed by state. Failed or incomplete reads throw
 * so they are not stored for six hours. The page still decides redirects from
 * request-time search params.
 */
function readStateFacilitiesBrowseFromNextCache(stateCode: string): Promise<StateBrowseLoad> {
  return unstable_cache(
    async (code: string) => {
      const load = await loadStateFacilitiesBrowseFresh(code);
      if (!stateBrowseLoadIsCacheable(load)) {
        throw new Error("state browse load is not cacheable");
      }
      return load;
    },
    ["state-facilities-browse"],
    {
      revalidate: STATE_BROWSE_REVALIDATE_SECONDS,
      tags: [`state-facilities-browse:${stateCode}`, "state-facilities-browse"],
    },
  )(stateCode);
}

export const loadStateFacilitiesBrowse = cache(async function loadStateFacilitiesBrowse(
  stateCode: string,
): Promise<StateBrowseLoad> {
  try {
    return await readStateFacilitiesBrowseFromNextCache(stateCode);
  } catch {
    return loadStateFacilitiesBrowseFresh(stateCode);
  }
});
