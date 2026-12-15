import { cache } from "react";
import { tryPublicSupabaseClient } from "@/lib/supabase/server";
import type { ListFacility } from "@/components/facility/FacilityListClient";
import type { CareCategory } from "@/lib/types";
import { contentAliasFields } from "@/lib/facility/aliases";
import { todayIsoDate } from "@/lib/data/inspectionDates";
import { collectInPages } from "@/lib/data/pageSelect";
import { isCountableCitation } from "@/lib/facility/countableCitation";
import { isHiddenOrAttachedRow } from "@/lib/facility/orHold";
import { cooldownOpenNow } from "@/lib/cache/failureCooldown";
import { settleLastGoodNow } from "@/lib/cache/lastGood";
import { LruMap } from "@/lib/cache/lruMap";
import { browseCitationCountsUnavailable } from "@/lib/facility/recordAvailability";

const stateFacilitiesMemory = new LruMap<string, ListFacility[]>(32);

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
export const loadStateFacilitiesBrowse = cache(async function loadStateFacilitiesBrowse(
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
        const ids = raw.map((f) => f.id);

        // Inspections — chunked to avoid URL-length limits and PostgREST's default
        // 1000-row cap. CA has thousands of inspections across ~2000 facilities;
        // without paging, a dense state is cut off and most homes show a blank citation count.
        const INSP_CHUNK = 150;
        const allInspData: Array<{ id: string; facility_id: string }> = [];
        for (let ci = 0; ci < ids.length; ci += INSP_CHUNK) {
          const chunk = ids.slice(ci, ci + INSP_CHUNK);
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
            console.error("[facilities] inspections chunk failed:", inspPage.error);
            countsIncomplete = true;
            break;
          }
          allInspData.push(...inspPage.rows);
        }

        const inspCountByFac = new Map<string, number>();
        const inspFacMap = new Map<string, string>();
        for (const i of allInspData) {
          inspCountByFac.set(i.facility_id, (inspCountByFac.get(i.facility_id) ?? 0) + 1);
          inspFacMap.set(i.id, i.facility_id);
        }

        const inspIds = allInspData.map((i) => i.id);

        // Deficiencies — chunked to avoid URL-length limits
        const DEF_CHUNK = 150;
        const allDefs: Array<{
          inspection_id: string;
          class: string | null;
          severity: number | null;
          code: string | null;
        }> = [];
        for (let ci = 0; ci < inspIds.length; ci += DEF_CHUNK) {
          const chunk = inspIds.slice(ci, ci + DEF_CHUNK);
          const defPage = await collectInPages<{
            inspection_id: string;
            class: string | null;
            severity: number | null;
            code: string | null;
          }>((from, to) =>
            supabase
              .from("deficiencies")
              .select("inspection_id, class, severity, code")
              .in("inspection_id", chunk)
              .order("id", { ascending: true })
              .range(from, to),
          );
          if (defPage.error) {
            console.error("[facilities] deficiencies chunk failed:", defPage.error);
            countsIncomplete = true;
            break;
          }
          allDefs.push(...defPage.rows);
        }

        const totalCitByFac = new Map<string, number>();
        const seriousCitByFac = new Map<string, number>();
        for (const d of allDefs) {
          const fid = inspFacMap.get(d.inspection_id);
          if (!fid) continue;
          if (isHiddenOrAttachedRow(stateCode, d.code)) continue;
          if (isCountableCitation(d.code)) {
            totalCitByFac.set(fid, (totalCitByFac.get(fid) ?? 0) + 1);
          }
          const isSerious = d.class === "Type A" || (d.severity ?? 0) >= 3;
          if (isSerious) seriousCitByFac.set(fid, (seriousCitByFac.get(fid) ?? 0) + 1);
        }

        facilities = raw.map((f) => ({
          id: f.id,
          name: f.name,
          city: f.city,
          street: f.street,
          zip: f.zip,
          city_slug: f.city_slug,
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
});
