import { isCountableCitationFor } from "@/lib/facility/orHold";
import { hasAnyInspection } from "@/lib/facility/inspectionPresence";
import { getServiceClient, tryPublicSupabaseClient } from "@/lib/supabase/server";
import { listingBucket } from "@/lib/facility/productionAllowList";
import {
  cohortSeverityStats,
  draftCohortSizes,
  draftNamedCohortSentence,
  inDraftCohort,
  sizeBand,
  valueRulePasses,
  type DraftLayerFigures,
  type GateHome,
} from "@/lib/facility/peerCohort";
import { draftPreviewEnabled } from "@/lib/facility/draftPreview";
import { waAfhBlocksPublish } from "@/lib/facility/waAfhPublishGate";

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
  facility_type?: string | null;
  or_facility_type?: string | null;
  state_code: string;
  wa_facility_type: string | null;
  state_records_checked_at: string | null;
  memory_care_disclosure_filed?: boolean | null;
  tx_alzheimer_certified?: boolean | null;
  az_license_level?: string | null;
  mo_level_of_care?: string | null;
  phone?: string | null;
  phone_override?: string | null;
  street?: string | null;
  latitude?: string | number | null;
  longitude?: string | number | null;
};

const FACILITY_COLUMNS =
  "id, name, slug, city_slug, beds, serves_memory_care, license_status, mc_review_status, publishable, license_status_detail, license_type, facility_type, or_facility_type, state_code, wa_facility_type, state_records_checked_at, memory_care_disclosure_filed, tx_alzheimer_certified, az_license_level, mo_level_of_care, phone, phone_override, street, latitude, longitude";

const VALUE_MONTHS: Record<string, number> = {
  CA: 36,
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

function contactComplete(row: FacilityRow): boolean {
  return valueRulePasses({
    phone: row.phone,
    phoneOverride: row.phone_override,
    street: row.street,
    latitude: row.latitude,
    longitude: row.longitude,
    freshVisit: true,
    reportOrDeficiency: true,
  });
}

/** `violations` is "(none)" when the Texas file says the visit cited nothing. */
type VisitRow = { id: string; facility_id: string; narrative: unknown; violations: string | null };

function narrativeOk(raw: unknown): boolean {
  if (!raw || typeof raw !== "object") return false;
  const text = String((raw as { narrative?: unknown }).narrative ?? "").trim();
  if (text.length < 100) return false;
  if (/^—:\s*WA DSHS report:/.test(text) || text.startsWith("WA DSHS report:")) return false;
  return true;
}

/**
 * Homes that are not already published and pass the value rule.
 * A memory-care label does not skip this set.
 */
async function valuePassIds(
  supabase: NonNullable<ReturnType<typeof tryPublicSupabaseClient>>,
  rows: FacilityRow[],
  state: string,
): Promise<Set<string>> {
  const months = VALUE_MONTHS[state] ?? 36;
  const since = new Date();
  since.setUTCMonth(since.getUTCMonth() - months);
  const iso = since.toISOString().slice(0, 10);
  const candidates = rows.filter((row) => {
    if (row.publishable === true) return false;
    if (!contactComplete(row)) return false;
    const bucket = listingBucket({
      id: row.id,
      stateCode: row.state_code,
      name: row.name,
      licenseType: row.license_type,
      facilityType: row.facility_type,
      orFacilityType: row.or_facility_type,
      waFacilityType: row.wa_facility_type,
      moLevelOfCare: row.mo_level_of_care,
    });
    return bucket !== "out";
  });
  const passed = new Set<string>();
  const chunk = 80;
  for (let i = 0; i < candidates.length; i += chunk) {
    const slice = candidates.slice(i, i + chunk).map((row) => row.id);
    const visits = await pageAll<VisitRow>((from, to) =>
      supabase
        .from("inspections")
        .select("id, facility_id, narrative:raw_data->narrative, violations:raw_data->>raw_state_violations")
        .in("facility_id", slice)
        .gte("inspection_date", iso)
        .order("id")
        .range(from, to)
        .then((result) => ({
          data: (result.data ?? null) as VisitRow[] | null,
          error: result.error,
        })),
    );
    const visitIds = visits.map((visit) => visit.id);
    const withDeficiency = new Set<string>();
    for (let j = 0; j < visitIds.length; j += 150) {
      const idSlice = visitIds.slice(j, j + 150);
      if (idSlice.length === 0) continue;
      const defs = await pageAll<{ inspection_id: string }>((from, to) =>
        supabase
          .from("deficiencies")
          .select("inspection_id")
          .in("inspection_id", idSlice)
          .order("id")
          .range(from, to)
          .then((result) => ({
            data: (result.data ?? null) as { inspection_id: string }[] | null,
            error: result.error,
          })),
      );
      for (const def of defs) withDeficiency.add(def.inspection_id);
    }
    for (const visit of visits) {
      if (withDeficiency.has(visit.id) || visit.violations === "(none)" || narrativeOk({ narrative: visit.narrative })) passed.add(visit.facility_id);
    }
  }
  return passed;
}

/**
 * Freshness for the draft list. A Washington adult family home uses the
 * DSHS records check, the same check production uses: the records have been
 * read, and no Tier 1 flag is waiting on a person. Other homes use the
 * inspection window. California has no window, so a licensed home is fresh.
 */
export function draftRowIsFresh(
  row: {
    state_code: string;
    wa_facility_type: string | null;
    state_records_checked_at: string | null;
  },
  hasRecentInspection: boolean,
  blockedByUnapprovedTier1: boolean,
  months: number | null,
): boolean {
  if (row.state_code.toUpperCase() === "WA" && (row.wa_facility_type ?? "") === "AFH") {
    return !waAfhBlocksPublish(
      row,
      blockedByUnapprovedTier1 ? { tier: 1, review_status: null } : null,
    );
  }
  if (months == null) return true;
  return hasRecentInspection;
}

function gateHome(
  row: FacilityRow,
  fresh: boolean,
  passesValue: boolean,
  inspectionCount: number,
): GateHome {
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
    name: row.name,
    facilityType: row.facility_type,
    orFacilityType: row.or_facility_type,
    waFacilityType: row.wa_facility_type,
    moLevelOfCare: row.mo_level_of_care,
    passesValue,
    inspectionCount,
  };
}

type FlagPage = {
  data: { facility_id: string }[] | null;
  error: { message: string } | null;
};

/**
 * Unapproved Tier 1 flags for the draft cohort. The anon key cannot see them:
 * the public policy only returns Tier 2/3, or Tier 1 after approval. This read
 * uses the service-role client. A query error throws. An empty result means
 * no open flag.
 */
export async function unapprovedTier1FlagIds(
  load: (from: number, to: number) => PromiseLike<FlagPage>,
): Promise<Set<string>> {
  const flags = await pageAll(load);
  const blocked = new Set<string>();
  for (const flag of flags) blocked.add(flag.facility_id);
  return blocked;
}

async function unapprovedTier1Ids(state: string): Promise<Set<string>> {
  if (state !== "WA") return new Set();
  const supabase = getServiceClient();
  return unapprovedTier1FlagIds((from, to) =>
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
}

/** Any inspections row, with or without a date. A query error throws. */
async function idsWithAnyInspection(
  supabase: NonNullable<ReturnType<typeof tryPublicSupabaseClient>>,
  ids: string[],
): Promise<Set<string>> {
  const found = new Set<string>();
  const chunk = 150;
  for (let index = 0; index < ids.length; index += chunk) {
    const slice = ids.slice(index, index + chunk);
    const visits = await pageAll<{ facility_id: string }>((from, to) =>
      supabase
        .from("inspections")
        .select("facility_id")
        .in("facility_id", slice)
        .order("id")
        .range(from, to)
        .then((result) => ({
          data: (result.data ?? null) as { facility_id: string }[] | null,
          error: result.error,
        })),
    );
    for (const visit of visits) found.add(visit.facility_id);
  }
  return found;
}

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
export type DraftCohortView = DraftLayerFigures & { peerSentence: string | null };

export async function loadDraftCohortCounts(input: {
  stateCode: string;
  beds: number | null;
  servesMemoryCare: boolean;
  facilityId?: string;
  stateName?: string;
  nursing?: boolean;
}): Promise<DraftCohortView | null> {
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

  const blockedAfh = await unapprovedTier1Ids(state);

  const valued = await valuePassIds(supabase, facilities, state);
  const inspectedIds = await idsWithAnyInspection(
    supabase,
    facilities.map((row) => row.id),
  );
  const homes: GateHome[] = facilities.map((row) => {
    const fresh = draftRowIsFresh(row, freshIds.has(row.id), blockedAfh.has(row.id), months);
    return gateHome(row, fresh, valued.has(row.id), inspectedIds.has(row.id) ? 1 : 0);
  });

  const band = sizeBand(input.beds);
  const layer = input.nursing ? "nursing" : "elder";
  const members = homes.filter(
    (home) =>
      inDraftCohort(home) &&
      sizeBand(home.beds) === band &&
      listingBucket(home) === layer &&
      hasAnyInspection(home.inspectionCount),
  );
  const counts = draftCohortSizes(homes, band);
  const scores = await severityByFacility(supabase, members, state);
  const severityValue = input.facilityId ? scores.get(input.facilityId) ?? null : null;
  const asMembers = (rows: GateHome[]) =>
    rows.map((home) => ({
      id: home.id,
      inspectionCount: home.inspectionCount ?? 0,
      severity: scores.get(home.id) ?? 0,
    }));
  const overallStats = cohortSeverityStats(asMembers(members));
  const memoryStats = cohortSeverityStats(asMembers(members.filter((home) => home.servesMemoryCare)));
  const figures: DraftLayerFigures = {
    overallN: counts.overall,
    memoryCareN: counts.memoryCare,
    nursing: input.nursing === true,
    nursingN: counts.nursing,
    severityValue,
    overallMedian: input.nursing ? null : overallStats.median,
    memoryCareMedian: input.nursing ? null : memoryStats.median,
    nursingMedian: input.nursing ? overallStats.median : null,
  };
  return {
    ...figures,
    peerSentence: input.stateName
      ? draftNamedCohortSentence({
          stateName: input.stateName,
          servesMemoryCare: input.servesMemoryCare,
          figures,
        })
      : null,
  };
}

type DeficiencyScoreRow = {
  inspection_id: string;
  code: string | null;
  severity: number | null;
  class: string | null;
  immediate_jeopardy: boolean | null;
};

function effectiveSeverity(row: DeficiencyScoreRow): number {
  if (row.severity != null && Number.isFinite(Number(row.severity))) return Number(row.severity);
  if (row.immediate_jeopardy) return 4;
  const label = (row.class ?? "").trim().toLowerCase();
  if (label === "type a") return 3;
  if (label === "type b") return 2;
  return 1;
}

function severityWeight(severity: number): number {
  if (severity === 1) return 1;
  if (severity === 2) return 3;
  if (severity === 3) return 10;
  return 25;
}

function bedsForScore(beds: number | null): number {
  return Math.max(beds ?? 1, 1);
}

/**
 * Weighted citations per bed, same weights as the snapshot: 1, 3, 10, 25.
 * Homes with no countable citation in 36 months score 0.
 */
async function severityByFacility(
  supabase: NonNullable<ReturnType<typeof tryPublicSupabaseClient>>,
  members: GateHome[],
  stateCode: string,
): Promise<Map<string, number>> {
  const scores = new Map<string, number>();
  const beds = new Map<string, number>();
  for (const home of members) {
    scores.set(home.id, 0);
    beds.set(home.id, bedsForScore(home.beds));
  }
  const since = new Date();
  since.setUTCMonth(since.getUTCMonth() - 36);
  const iso = since.toISOString().slice(0, 10);
  const ids = members.map((home) => home.id);
  const facilityByVisit = new Map<string, string>();
  for (let i = 0; i < ids.length; i += 150) {
    const slice = ids.slice(i, i + 150);
    const visits = await pageAll<{ id: string; facility_id: string }>((from, to) =>
      supabase
        .from("inspections")
        .select("id, facility_id")
        .in("facility_id", slice)
        .gte("inspection_date", iso)
        .order("id")
        .range(from, to)
        .then((result) => ({
          data: (result.data ?? null) as { id: string; facility_id: string }[] | null,
          error: result.error,
        })),
    );
    for (const visit of visits) facilityByVisit.set(visit.id, visit.facility_id);
  }
  const visitIds = [...facilityByVisit.keys()];
  for (let i = 0; i < visitIds.length; i += 150) {
    const slice = visitIds.slice(i, i + 150);
    const rows = await pageAll<DeficiencyScoreRow>((from, to) =>
      supabase
        .from("deficiencies")
        .select("inspection_id, code, severity, class, immediate_jeopardy")
        .in("inspection_id", slice)
        .order("id")
        .range(from, to)
        .then((result) => ({
          data: (result.data ?? null) as DeficiencyScoreRow[] | null,
          error: result.error,
        })),
    );
    for (const row of rows) {
      if (!isCountableCitationFor(stateCode, row.code)) continue;
      const facilityId = facilityByVisit.get(row.inspection_id);
      if (!facilityId || !scores.has(facilityId)) continue;
      const weight = severityWeight(effectiveSeverity(row));
      scores.set(facilityId, (scores.get(facilityId) ?? 0) + weight / (beds.get(facilityId) ?? 1));
    }
  }
  return scores;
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
  nursing: boolean;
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
  const valued = await valuePassIds(supabase, facilities, state);
  const inspectedIds = await idsWithAnyInspection(
    supabase,
    facilities.map((row) => row.id),
  );
  const blockedAfh = await unapprovedTier1Ids(state);

  const listed: DraftCityHome[] = [];
  for (const row of facilities) {
    const fresh = draftRowIsFresh(row, freshIds.has(row.id), blockedAfh.has(row.id), months);
    const home = gateHome(row, fresh, valued.has(row.id), inspectedIds.has(row.id) ? 1 : 0);
    if (!inDraftCohort(home) || !row.slug || !row.name) continue;
    listed.push({
      id: row.id,
      name: row.name,
      slug: row.slug,
      citySlug: row.city_slug ?? input.citySlugs[0] ?? "",
      nursing: listingBucket(home) === "nursing",
      beds: row.beds,
      servesMemoryCare: row.serves_memory_care === true,
      memoryCareDisclosureFiled: row.memory_care_disclosure_filed === true,
      txAlzheimerCertified: row.tx_alzheimer_certified === true,
      azLicenseLevel: row.az_license_level ?? null,
    });
  }
  return listed;
}
