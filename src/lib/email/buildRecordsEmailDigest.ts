import { canonicalFor } from "@/lib/seo/canonical";
import { formatFacilityName } from "@/lib/facility/displayName";
import { chunkIds } from "@/lib/data/inspectionDates";
import { visitKindLabel } from "@/lib/facility/visitLabel";
import { getServiceClient } from "@/lib/supabase/server";
import { stateFromCode } from "@/lib/states";
import { getStateProfileConfig, profileFacilityType } from "@/lib/states/profileConfig";
import type { WatchWelcomeDigest } from "@/lib/watch/buildWatchWelcomeDigest";
import {
  EMAIL_PEER_COMPARISON_LINE,
  RECORDS_SINCE,
  formatInspectionRecord,
  type RecordFinding,
  type RecordVisit,
} from "@/lib/email/formatInspectionRecord";

const PAGE = 1000;

type FacilityRow = {
  id: string;
  name: string;
  slug: string;
  city: string;
  city_slug: string;
  state_code: string;
  license_number: string | null;
  beds: number | null;
  facility_type: string | null;
  wa_facility_type: string | null;
  co_care_setting: string | null;
};

function formatShortDate(iso: string): string {
  const day = iso.slice(0, 10);
  const date = new Date(`${day}T12:00:00Z`);
  if (Number.isNaN(date.getTime())) return day;
  return new Intl.DateTimeFormat("en-US", {
    timeZone: "UTC",
    year: "numeric",
    month: "short",
    day: "numeric",
  }).format(date);
}

function quietLine(lastDate: string | null, olderVisitCount: number): string {
  if (!lastDate) {
    return olderVisitCount > 0
      ? "No inspections since January 1, 2021 are in the file we hold."
      : "No inspections are in the file we hold.";
  }
  const last = new Date(`${lastDate.slice(0, 10)}T12:00:00Z`);
  const days = Math.floor((Date.now() - last.getTime()) / (1000 * 60 * 60 * 24));
  const formatted = formatShortDate(lastDate);
  if (days <= 45) {
    return `Last state activity: ${formatted} (${days} day${days === 1 ? "" : "s"} ago).`;
  }
  const months = Math.max(1, Math.round(days / 30));
  return `No new state activity since ${formatted} — about ${months} month${months === 1 ? "" : "s"} of quiet in the public file.`;
}

function readRaw(value: unknown): RecordVisit["raw"] {
  if (!value || typeof value !== "object") return null;
  const row = value as Record<string, unknown>;
  const text = (key: string): string | null => (typeof row[key] === "string" ? row[key] : null);
  return {
    outcome: text("outcome"),
    narrative: text("narrative"),
    inspection_type_raw: text("inspection_type_raw"),
    survey_category: text("survey_category"),
    survey_subtype: text("survey_subtype"),
    full_book_type: text("full_book_type"),
    visit_sequence: text("visit_sequence"),
  };
}

/**
 * The inspection record promised on the facility page.
 * Quotes the state file since 2021. Does not call facility_snapshot.
 * Returns null when the file cannot be loaded, so we do not send a blank record.
 */
export async function buildRecordsEmailDigest(
  facilityId: string,
  unsubscribeToken: string,
  alerts: boolean,
): Promise<WatchWelcomeDigest | null> {
  const supabase = getServiceClient();
  const { data: facility, error: facilityError } = await supabase
    .from("facilities")
    .select(
      "id, name, slug, city, city_slug, state_code, license_number, beds, facility_type, wa_facility_type, co_care_setting",
    )
    .eq("id", facilityId)
    .maybeSingle();

  if (facilityError || !facility) {
    console.error("[records-email] facility load error:", facilityError?.message ?? "not found");
    return null;
  }
  const home = facility as FacilityRow;

  const inspectionRows: Array<{
    id: string;
    inspection_date: string;
    inspection_type: string | null;
    is_complaint: boolean | null;
    narrative_summary: string | null;
    source_url: string | null;
    raw_data: unknown;
  }> = [];
  for (let from = 0; ; from += PAGE) {
    const page = await supabase
      .from("inspections")
      .select("id, inspection_date, inspection_type, is_complaint, narrative_summary, source_url, raw_data")
      .eq("facility_id", facilityId)
      .gte("inspection_date", RECORDS_SINCE)
      .order("inspection_date", { ascending: false })
      .order("id", { ascending: true })
      .range(from, from + PAGE - 1);
    if (page.error) {
      console.error("[records-email] inspections error:", page.error.message);
      return null;
    }
    const rows = page.data ?? [];
    inspectionRows.push(...rows);
    if (rows.length < PAGE) break;
  }

  const older = await supabase
    .from("inspections")
    .select("id", { count: "exact", head: true })
    .eq("facility_id", facilityId)
    .lt("inspection_date", RECORDS_SINCE);
  if (older.error || older.count == null) {
    console.error("[records-email] older inspection count error:", older.error?.message ?? "no count");
    return null;
  }

  const findingRows: RecordFinding[] = [];
  for (const ids of chunkIds(inspectionRows.map((row) => row.id))) {
    for (let from = 0; ; from += PAGE) {
      const page = await supabase
        .from("deficiencies")
        .select(
          "id, inspection_id, class, code, severity, scope_severity_code, immediate_jeopardy, description, inspector_narrative, state_severity_raw, is_repeat, plan_of_correction, civil_money_penalty, status",
        )
        .in("inspection_id", ids)
        .order("id", { ascending: true })
        .range(from, from + PAGE - 1);
      if (page.error) {
        console.error("[records-email] findings error:", page.error.message);
        return null;
      }
      const rows = page.data ?? [];
      for (const row of rows) {
        findingRows.push({
          id: row.id,
          inspectionId: row.inspection_id,
          class: row.class,
          code: row.code,
          severity: row.severity,
          scopeSeverityCode: row.scope_severity_code,
          immediateJeopardy: row.immediate_jeopardy === true,
          description: row.description,
          inspectorNarrative: row.inspector_narrative,
          stateSeverityRaw: row.state_severity_raw,
          isRepeat: row.is_repeat === true,
          planOfCorrection: row.plan_of_correction,
          civilMoneyPenalty: row.civil_money_penalty,
          status: row.status,
        });
      }
      if (rows.length < PAGE) break;
    }
  }

  const state = stateFromCode(home.state_code);
  const stateSlug = state?.slug ?? home.state_code.toLowerCase();
  const facilityUrl = canonicalFor(`/${stateSlug}/${home.city_slug}/${home.slug}`);
  const cfg = getStateProfileConfig(
    home.state_code,
    profileFacilityType({
      state_code: home.state_code,
      facility_type: home.facility_type,
      wa_facility_type: home.wa_facility_type,
      co_care_setting: home.co_care_setting === "NH" ? "NH" : home.co_care_setting === "ALR" ? "ALR" : null,
    }),
  );

  const visits: RecordVisit[] = inspectionRows.map((row) => ({
    id: row.id,
    inspectionDate: row.inspection_date,
    inspectionType: row.inspection_type,
    isComplaint: row.is_complaint === true,
    narrativeSummary: row.narrative_summary,
    sourceUrl: row.source_url,
    raw: readRaw(row.raw_data),
  }));

  const formatted = formatInspectionRecord({
    cfg,
    visits,
    findings: findingRows,
    olderVisitCount: older.count,
    alerts,
    facilityUrl,
  });

  const newest = visits[0]
    ? [...visits].sort((a, b) => b.inspectionDate.localeCompare(a.inspectionDate))[0]
    : null;
  const displayName = formatFacilityName(home.name);
  const cityState = `${home.city}, ${home.state_code}`;
  const beds = home.beds ? `${home.beds} licensed beds` : "licensed capacity on file";
  const license = home.license_number ? `License ${home.license_number}` : "License not on file";

  return {
    facilityName: displayName,
    facilityUrl,
    cityState,
    licenseNumber: home.license_number ?? "—",
    recordSummary: `${displayName}. ${formatted.recordSummary}`,
    lastActivityDate: newest ? formatShortDate(newest.inspectionDate) : "—",
    lastActivityType: newest
      ? visitKindLabel({
          is_complaint: newest.isComplaint,
          inspection_type: newest.inspectionType,
          source_agency: `${home.state_code}-`,
          raw_data: newest.raw,
        })
      : "—",
    quietPeriodLine: quietLine(newest?.inspectionDate ?? null, older.count),
    recentEventsText: formatted.recentEventsText,
    statsLine: `${cityState} · ${license} · ${beds}`,
    severityRankLine: EMAIL_PEER_COMPARISON_LINE,
    whatWeWatch: alerts
      ? "You are also signed up to hear when the state posts a new inspection of this home."
      : "",
    unsubscribeUrl: canonicalFor(`/watch/unsubscribe/${unsubscribeToken}`),
  };
}
