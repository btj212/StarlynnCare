import { cooldownOpenNow, tripDbCooldown } from "@/lib/cache/failureCooldown";
import { formatFacilityName } from "@/lib/facility/displayName";
import { isUsableInspectionDate, todayIsoDate } from "@/lib/data/inspectionDates";
import { collectInPages } from "@/lib/data/pageSelect";
import { formatRecordDate } from "@/lib/format/formatRecordDate";
import { tryPublicSupabaseClient } from "@/lib/supabase/server";
import { isCountableCitation } from "@/lib/facility/countableCitation";
import { stateReportLink } from "@/lib/facility/stateReportLink";

/**
 * Arizona Care Check successor links live in facilities.license_status_detail.
 *
 * A closed row names the new row:
 *   "... = StarlynnCare row {uuid} (unpublished)."
 * A new row names the old rows:
 *   "... previous StarlynnCare row(s): {uuid} (NAME, LICENSE); {uuid} (...)"
 *
 * TODO: a structured column (successor_facility_id on the closed row, and the
 * old ids on the new row) would be better than parsing this note.
 */

const UUID = "[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}";
const SUCCESSOR_ROW = new RegExp(`StarlynnCare row (${UUID})`, "i");
const PREDECESSOR_BLOCK = /previous StarlynnCare row\(s\):\s*([\s\S]*)$/i;

export type PreviousFacilityInspection = {
  id: string;
  dateLabel: string;
  citationCount: number;
  sourceUrl: string | null;
};

export type PreviousFacilityAtAddress = {
  id: string;
  name: string;
  licenseNumber: string | null;
  /** Null when the row has no stored license dates. */
  licensedLabel: string | null;
  inspections: PreviousFacilityInspection[];
};

export type AddressSuccessorLink = {
  name: string;
  href: string;
};

export type AddressHistory = {
  previousFacilities: PreviousFacilityAtAddress[];
  successor: AddressSuccessorLink | null;
  /** Set when a read failed. The lists above are empty in that case, not a checked zero. */
  degradedReason: string | null;
};

const EMPTY_HISTORY: AddressHistory = {
  previousFacilities: [],
  successor: null,
  degradedReason: null,
};

function addressReadFailed(message: string): string {
  tripDbCooldown(Date.now(), "profile");
  console.error(`[addressSuccessor] ${message}`);
  return `address-history: ${message}`;
}

export function successorRowIdFromNote(note: string | null | undefined): string | null {
  if (!note) return null;
  const match = SUCCESSOR_ROW.exec(note);
  return match ? match[1].toLowerCase() : null;
}

export function predecessorRowIdsFromNote(note: string | null | undefined): string[] {
  if (!note) return [];
  const block = PREDECESSOR_BLOCK.exec(note);
  if (!block) return [];
  const ids = block[1].match(new RegExp(UUID, "gi")) ?? [];
  const seen = new Set<string>();
  const out: string[] = [];
  for (const id of ids) {
    const key = id.toLowerCase();
    if (seen.has(key)) continue;
    seen.add(key);
    out.push(key);
  }
  return out;
}

/** True when this note is an old row naming `facilityId` as the new home. */
export function noteNamesSuccessor(
  note: string | null | undefined,
  facilityId: string,
): boolean {
  const named = successorRowIdFromNote(note);
  return named != null && named === facilityId.toLowerCase();
}

export function licensedDatesLabel(input: {
  initial: string | null;
  expiration: string | null;
  closed: string | null;
}): string | null {
  const start = isoDay(input.initial);
  const closed = isoDay(input.closed);
  const expiration = isoDay(input.expiration);
  const end = closed ?? expiration;
  if (!start && !end) return null;
  if (start && end) return `Licensed ${formatRecordDate(start)} to ${formatRecordDate(end)}`;
  if (start) return `Licensed ${formatRecordDate(start)}`;
  if (closed) return `License closed ${formatRecordDate(closed)}`;
  return `License through ${formatRecordDate(end!)}`;
}

function isoDay(value: string | null | undefined): string | null {
  const day = value?.trim().slice(0, 10) ?? "";
  return /^\d{4}-\d{2}-\d{2}$/.test(day) ? day : null;
}

function httpUrl(value: string | null | undefined): string | null {
  const url = value?.trim() ?? "";
  return /^https?:\/\//i.test(url) ? url : null;
}

type PredecessorRow = {
  id: string;
  name: string;
  license_number: string | null;
  license_status_detail: string | null;
  initial_license_date: string | null;
  license_expiration: string | null;
  license_closed_date: string | null;
};

type InspectionHit = {
  id: string;
  facility_id: string;
  inspection_date: string;
  source_url: string | null;
};

type DeficiencyHit = { inspection_id: string; code: string | null };

/**
 * Previous facilities whose status-detail note names this row as the successor,
 * plus a link to the successor when this row is closed and that home is public.
 * Arizona only. Other states are not queried.
 */
type AddressDb = NonNullable<ReturnType<typeof tryPublicSupabaseClient>>;

export async function loadAddressHistory(
  input: {
    facilityId: string;
    stateCode: string;
    stateSlug: string;
    licenseStatus: string | null;
    licenseStatusDetail: string | null;
  },
  db?: AddressDb | null,
): Promise<AddressHistory> {
  if (input.stateCode.toUpperCase() !== "AZ") return EMPTY_HISTORY;
  if (cooldownOpenNow("profile")) {
    return { ...EMPTY_HISTORY, degradedReason: "address-history: database cooldown" };
  }
  const supabase = db === undefined ? tryPublicSupabaseClient() : db;
  if (!supabase) return EMPTY_HISTORY;

  const closed = (input.licenseStatus ?? "").trim().toUpperCase() === "CLOSED";
  const [previous, successor] = await Promise.all([
    loadPredecessors(input.facilityId, supabase),
    closed
      ? loadSuccessorLink(input.licenseStatusDetail, input.stateSlug, supabase)
      : Promise.resolve({ value: null as AddressSuccessorLink | null, reason: null as string | null }),
  ]);
  const degradedReason = previous.reason ?? successor.reason;
  if (degradedReason) {
    return { previousFacilities: [], successor: null, degradedReason };
  }
  return {
    previousFacilities: previous.value,
    successor: successor.value,
    degradedReason: null,
  };
}

async function loadPredecessors(
  facilityId: string,
  supabase: AddressDb,
): Promise<{ value: PreviousFacilityAtAddress[]; reason: string | null }> {
  const { data, error } = await supabase
    .from("facilities")
    .select(
      "id, name, license_number, license_status_detail, initial_license_date, license_expiration, license_closed_date",
    )
    .eq("state_code", "AZ")
    .ilike("license_status_detail", `%StarlynnCare row ${facilityId}%`)
    .neq("id", facilityId)
    .limit(12);
  if (error) return { value: [], reason: addressReadFailed(error.message) };
  if (!data) return { value: [], reason: null };

  const rows = (data as PredecessorRow[])
    .filter((row) => noteNamesSuccessor(row.license_status_detail, facilityId))
    .sort((a, b) => a.name.localeCompare(b.name));
  if (rows.length === 0) return { value: [], reason: null };

  const inspections = await loadInspections(rows.map((row) => row.id), supabase);
  if (inspections.reason) return { value: [], reason: inspections.reason };
  return {
    value: rows.map((row) => ({
      id: row.id,
      name: formatFacilityName(row.name),
      licenseNumber: row.license_number,
      licensedLabel: licensedDatesLabel({
        initial: row.initial_license_date,
        expiration: row.license_expiration,
        closed: row.license_closed_date,
      }),
      inspections: inspections.value.get(row.id) ?? [],
    })),
    reason: null,
  };
}

async function loadInspections(
  facilityIds: string[],
  supabase: AddressDb,
): Promise<{ value: Map<string, PreviousFacilityInspection[]>; reason: string | null }> {
  const grouped = new Map<string, PreviousFacilityInspection[]>();
  if (facilityIds.length === 0) return { value: grouped, reason: null };

  const today = todayIsoDate();
  const batches = await Promise.all(
    facilityIds.map(async (facilityId) => {
      const { data, error } = await supabase
        .from("inspections")
        .select("id, facility_id, inspection_date, source_url")
        .eq("facility_id", facilityId)
        .lte("inspection_date", today)
        .order("inspection_date", { ascending: false })
        .limit(50);
      if (error) return { error: error.message, rows: [] as InspectionHit[] };
      return {
        error: null as string | null,
        rows: ((data ?? []) as InspectionHit[]).filter((row) =>
          isUsableInspectionDate(row.inspection_date, today),
        ),
      };
    }),
  );
  const failedBatch = batches.find((batch) => batch.error);
  if (failedBatch?.error) {
    return { value: grouped, reason: addressReadFailed(failedBatch.error) };
  }
  const perFacility = new Map<string, InspectionHit[]>();
  for (const batch of batches) {
    if (batch.rows.length === 0) continue;
    perFacility.set(batch.rows[0].facility_id, batch.rows);
  }
  const inspections = batches.flatMap((batch) => batch.rows);

  const ids = inspections.map((row) => row.id);
  const counts = new Map<string, number>();
  for (let index = 0; index < ids.length; index += 80) {
    const chunk = ids.slice(index, index + 80);
    const page = await collectInPages<DeficiencyHit>((from, to) =>
      supabase
        .from("deficiencies")
        .select("inspection_id, code")
        .in("inspection_id", chunk)
        .order("id", { ascending: true })
        .range(from, to),
    );
    if (page.error) return { value: grouped, reason: addressReadFailed(page.error) };
    for (const row of page.rows) {
      if (!isCountableCitation(row.code)) continue;
      counts.set(row.inspection_id, (counts.get(row.inspection_id) ?? 0) + 1);
    }
  }

  for (const [facilityId, rows] of perFacility) {
    grouped.set(
      facilityId,
      rows.map((row) => ({
        id: row.id,
        dateLabel: formatRecordDate(row.inspection_date),
        citationCount: counts.get(row.id) ?? 0,
        sourceUrl: httpUrl(stateReportLink(row.source_url)?.href ?? null),
      })),
    );
  }
  return { value: grouped, reason: null };
}

async function loadSuccessorLink(
  detail: string | null,
  stateSlug: string,
  supabase: AddressDb,
): Promise<{ value: AddressSuccessorLink | null; reason: string | null }> {
  const successorId = successorRowIdFromNote(detail);
  if (!successorId) return { value: null, reason: null };
  const { data, error } = await supabase
    .from("facilities")
    .select("name, slug, city_slug, publishable")
    .eq("id", successorId)
    .maybeSingle();
  if (error) return { value: null, reason: addressReadFailed(error.message) };
  if (!data) return { value: null, reason: null };
  const row = data as {
    name: string;
    slug: string | null;
    city_slug: string | null;
    publishable: boolean;
  };
  if (!row.publishable || !row.slug || !row.city_slug) return { value: null, reason: null };
  return {
    value: {
      name: formatFacilityName(row.name),
      href: `/${stateSlug}/${row.city_slug}/${row.slug}`,
    },
    reason: null,
  };
}
