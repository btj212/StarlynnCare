import { tryPublicSupabaseClient } from "@/lib/supabase/server";
import {
  cohortSizes,
  eligibleUnderNewGate,
  sizeBand,
  type GateHome,
} from "@/lib/facility/peerCohort";
import { draftPreviewEnabled } from "@/lib/facility/draftPreview";

const FRESHNESS_MONTHS: Record<string, number | null> = {
  CA: null,
  TX: 48,
  OR: 36,
  MN: 48,
  WA: 48,
  UT: 36,
  IL: 36,
  PA: 36,
  AZ: 36,
  MO: 36,
  CO: 36,
};

type FacilityRow = {
  id: string;
  name?: string;
  slug?: string;
  city_slug?: string;
  beds: number | null;
  serves_memory_care: boolean | null;
  license_status: string | null;
  mc_review_status: string | null;
  publishable: boolean | null;
  license_status_detail: string | null;
  license_type: string | null;
  state_code: string;
  wa_facility_type: string | null;
  state_records_checked_at: string | null;
  memory_care_disclosure_filed?: boolean | null;
  tx_alzheimer_certified?: boolean | null;
  az_license_level?: string | null;
};

const FACILITY_COLUMNS =
  "id, name, slug, city_slug, beds, serves_memory_care, license_status, mc_review_status, publishable, license_status_detail, license_type, state_code, wa_facility_type, state_records_checked_at, memory_care_disclosure_filed, tx_alzheimer_certified, az_license_level";

async function pageAll<T>(
  load: (
    from: number,
    to: number,
  ) => PromiseLike<{ data: T[] | null; error: { message: string } | null }>,
): Promise<T[]> {
  const pageSize = 1000;
  const rows: T[] = [];
  for (let from = 0; ; from += pageSize) {
    const { data, error } = await load(from, from + pageSize - 1);
    if (error) throw new Error(error.message);
    const page = data ?? [];
    rows.push(...page);
    if (page.length < pageSize) break;
  }
  return rows;
}

/**
 * Real cohort counts for the draft view. Uses the new gate in memory so the
 * numbers match a later publish, and does not write. Returns null outside preview.
 */
export async function loadDraftCohortCounts(input: {
  stateCode: string;
  beds: number | null;
  servesMemoryCare: boolean;
}): Promise<{ overallN: number; memoryCareN: number } | null> {
  if (!draftPreviewEnabled()) return null;
  const supabase = tryPublicSupabaseClient();
  if (!supabase) return null;

  const state = input.stateCode.toUpperCase();
  const months = FRESHNESS_MONTHS[state];
  const facilities = await pageAll<FacilityRow>((from, to) =>
    supabase
      .from("facilities")
      .select(FACILITY_COLUMNS)
      .eq("state_code", state)
      .order("id")
      .range(from, to)
      .then((result) => ({
        data: (result.data ?? null) as FacilityRow[] | null,
        error: result.error,
      })),
  );

  const freshIds = new Set<string>();
  if (months != null) {
    const since = new Date();
    since.setUTCMonth(since.getUTCMonth() - months);
    const iso = since.toISOString().slice(0, 10);
    const ids = facilities.map((row) => row.id);
    const chunk = 150;
    for (let i = 0; i < ids.length; i += chunk) {
      const slice = ids.slice(i, i + chunk);
      const visits = await pageAll<{ facility_id: string }>((from, to) =>
        supabase
          .from("inspections")
          .select("facility_id")
          .in("facility_id", slice)
          .gte("inspection_date", iso)
          .order("id")
          .range(from, to)
          .then((result) => ({
            data: (result.data ?? null) as { facility_id: string }[] | null,
            error: result.error,
          })),
      );
      for (const visit of visits) freshIds.add(visit.facility_id);
    }
  }

  const blockedAfh = new Set<string>();
  if (state === "WA") {
    const flags = await pageAll<{ facility_id: string }>((from, to) =>
      supabase
        .from("facility_compliance_flags")
        .select("facility_id")
        .eq("tier", 1)
        .or("review_status.is.null,review_status.neq.approved")
        .order("facility_id")
        .range(from, to)
        .then((result) => ({
          data: (result.data ?? null) as { facility_id: string }[] | null,
          error: result.error,
        })),
    );
    for (const flag of flags) blockedAfh.add(flag.facility_id);
  }

  const homes: GateHome[] = facilities.map((row) => {
    let fresh = months == null;
    if (state === "WA" && (row.wa_facility_type ?? "") === "AFH") {
      fresh = row.state_records_checked_at != null && !blockedAfh.has(row.id);
    } else if (months != null) {
      fresh = freshIds.has(row.id);
    }
    return {
      id: row.id,
      beds: row.beds,
      servesMemoryCare: row.serves_memory_care === true,
      licenseStatus: row.license_status,
      mcReviewStatus: row.mc_review_status,
      fresh,
      publishable: row.publishable === true,
      licenseStatusDetail: row.license_status_detail,
      licenseType: row.license_type,
      stateCode: row.state_code,
    };
  });

  const counts = cohortSizes(homes, sizeBand(input.beds));
  return { overallN: counts.overall, memoryCareN: counts.memoryCare };
}

export type DraftCityHome = {
  id: string;
  name: string;
  slug: string;
  citySlug: string;
  beds: number | null;
  servesMemoryCare: boolean;
  memoryCareDisclosureFiled: boolean;
  txAlzheimerCertified: boolean;
  azLicenseLevel: string | null;
};

/**
 * Homes in one city that the new gate would list. Preview only. Read-only.
 * Returns null when the draft path is off.
 */
export async function loadDraftCityHomes(input: {
  stateCode: string;
  citySlugs: readonly string[];
}): Promise<DraftCityHome[] | null> {
  if (!draftPreviewEnabled()) return null;
  const supabase = tryPublicSupabaseClient();
  if (!supabase) return null;
  const state = input.stateCode.toUpperCase();
  const months = FRESHNESS_MONTHS[state];
  const facilities = await pageAll<FacilityRow>((from, to) =>
    supabase
      .from("facilities")
      .select(FACILITY_COLUMNS)
      .eq("state_code", state)
      .in("city_slug", input.citySlugs)
      .order("name")
      .range(from, to)
      .then((result) => ({
        data: (result.data ?? null) as FacilityRow[] | null,
        error: result.error,
      })),
  );

  const freshIds = new Set<string>();
  if (months != null) {
    const since = new Date();
    since.setUTCMonth(since.getUTCMonth() - months);
    const iso = since.toISOString().slice(0, 10);
    const ids = facilities.map((row) => row.id);
    for (let i = 0; i < ids.length; i += 150) {
      const slice = ids.slice(i, i + 150);
      const visits = await pageAll<{ facility_id: string }>((from, to) =>
        supabase
          .from("inspections")
          .select("facility_id")
          .in("facility_id", slice)
          .gte("inspection_date", iso)
          .order("id")
          .range(from, to)
          .then((result) => ({
            data: (result.data ?? null) as { facility_id: string }[] | null,
            error: result.error,
          })),
      );
      for (const visit of visits) freshIds.add(visit.facility_id);
    }
  }

  const listed: DraftCityHome[] = [];
  for (const row of facilities) {
    let fresh = months == null;
    if (months != null) fresh = freshIds.has(row.id);
    const ok = eligibleUnderNewGate({
      licenseStatus: row.license_status,
      mcReviewStatus: row.mc_review_status,
      fresh,
      publishable: row.publishable === true,
      licenseStatusDetail: row.license_status_detail,
      licenseType: row.license_type,
      stateCode: row.state_code,
    });
    if (!ok || !row.slug || !row.name) continue;
    listed.push({
      id: row.id,
      name: row.name,
      slug: row.slug,
      citySlug: row.city_slug ?? input.citySlugs[0] ?? "",
      beds: row.beds,
      servesMemoryCare: row.serves_memory_care === true,
      memoryCareDisclosureFiled: row.memory_care_disclosure_filed === true,
      txAlzheimerCertified: row.tx_alzheimer_certified === true,
      azLicenseLevel: row.az_license_level ?? null,
    });
  }
  return listed;
}
