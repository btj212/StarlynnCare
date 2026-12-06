import { canonicalFor } from "@/lib/seo/canonical";
import { EMAIL_PEER_COMPARISON_LINE } from "@/lib/email/formatInspectionRecord";
import { getServiceClient } from "@/lib/supabase/server";
import { formatFacilityName } from "@/lib/facility/displayName";
import { visitKindLabel, type VisitKindInput } from "@/lib/facility/visitLabel";
import { stateFromCode } from "@/lib/states";

export type WatchWelcomeDigest = {
  facilityName: string;
  facilityUrl: string;
  cityState: string;
  licenseNumber: string;
  recordSummary: string;
  lastActivityDate: string;
  lastActivityType: string;
  quietPeriodLine: string;
  recentEventsText: string;
  statsLine: string;
  severityRankLine: string;
  whatWeWatch: string;
  unsubscribeUrl: string;
};

type InspectionRow = {
  inspection_date: string;
  inspection_type: string | null;
  is_complaint: boolean | null;
  raw_data: VisitKindInput["raw_data"];
};

function fmtDate(iso: string): string {
  return new Date(iso + "T12:00:00").toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  });
}

function fmtInspectionLabel(insp: InspectionRow): string {
  return visitKindLabel({
    is_complaint: insp.is_complaint === true,
    inspection_type: insp.inspection_type,
    raw_data: insp.raw_data,
  });
}

function quietPeriodLine(lastDate: string | null): string {
  if (!lastDate) return "No inspections in the records we hold.";
  const last = new Date(lastDate + "T12:00:00");
  const now = new Date();
  const days = Math.floor((now.getTime() - last.getTime()) / (1000 * 60 * 60 * 24));
  const formatted = fmtDate(lastDate);
  if (days <= 45) {
    return `Last state activity: ${formatted} (${days} day${days === 1 ? "" : "s"} ago).`;
  }
  const months = Math.round(days / 30);
  return `No new state activity since ${formatted} — about ${months} month${months === 1 ? "" : "s"} of quiet in the public file.`;
}

function recentEventsText(inspections: InspectionRow[]): string {
  if (inspections.length === 0) return "No inspections in the records we hold.";
  return inspections
    .slice(0, 3)
    .map((insp) => `• ${fmtDate(insp.inspection_date)} — ${fmtInspectionLabel(insp)}`)
    .join("\n");
}

/**
 * Short watch confirmation. Recent visit dates only.
 * The peer comparison stays on the profile page, not in this email.
 */
export async function buildWatchWelcomeDigest(
  facilityId: string,
  unsubscribeToken: string,
): Promise<WatchWelcomeDigest | null> {
  const supabase = getServiceClient();

  const { data: facility, error: facErr } = await supabase
    .from("facilities")
    .select("id, name, slug, city, city_slug, state_code, license_number, beds")
    .eq("id", facilityId)
    .maybeSingle();

  if (facErr || !facility) {
    console.error("[watch-digest] facility load error:", facErr?.message ?? "not found");
    return null;
  }

  const stateSlug = stateFromCode(facility.state_code)?.slug ?? facility.state_code.toLowerCase();
  const facilityUrl = canonicalFor(`/${stateSlug}/${facility.city_slug}/${facility.slug}`);

  const { data: inspections, error: inspErr } = await supabase
    .from("inspections")
    .select("inspection_date, inspection_type, is_complaint, raw_data")
    .eq("facility_id", facilityId)
    .order("inspection_date", { ascending: false })
    .limit(5);

  if (inspErr) {
    console.error("[watch-digest] inspections error:", inspErr.message);
  }

  const inspRows = (inspections ?? []) as InspectionRow[];
  const last = inspRows[0] ?? null;

  const license = facility.license_number ?? "—";
  const cityState = `${facility.city}, ${facility.state_code}`;
  const beds = facility.beds ? `${facility.beds} licensed beds` : "licensed capacity on file";

  const displayName = formatFacilityName(facility.name);
  const recordSummary = last
    ? `${displayName}: recent inspections are listed below.`
    : `${displayName} is on your watch list.`;

  return {
    facilityName: displayName,
    facilityUrl,
    cityState,
    licenseNumber: license,
    recordSummary,
    lastActivityDate: last ? fmtDate(last.inspection_date) : "—",
    lastActivityType: last ? fmtInspectionLabel(last) : "—",
    quietPeriodLine: quietPeriodLine(last?.inspection_date ?? null),
    recentEventsText: recentEventsText(inspRows),
    statsLine: `${cityState} · ${beds}`,
    severityRankLine: EMAIL_PEER_COMPARISON_LINE,
    whatWeWatch: [
      "• A new inspection visit, including one that adds no citation",
      "• New violations or regulatory actions for this facility",
      "• License or memory-care endorsement status changes",
    ].join("\n"),
    unsubscribeUrl: canonicalFor(`/watch/unsubscribe/${unsubscribeToken}`),
  };
}
