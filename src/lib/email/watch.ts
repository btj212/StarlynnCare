import { canonicalFor } from "@/lib/seo/canonical";
import { EMAIL_PEER_COMPARISON_LINE } from "@/lib/email/formatInspectionRecord";
import type { WatchWelcomeDigest } from "@/lib/watch/buildWatchWelcomeDigest";
import type { TourEmailDigest } from "@/lib/email/buildTourEmailDigest";

// ─── shared Loops send helper ──────────────────────────────────────────────

async function sendLoopsTransactional(
  to: string,
  transactionalId: string,
  dataVariables: Record<string, string>,
): Promise<boolean> {
  const apiKey = process.env.LOOPS_API_KEY;
  if (!apiKey) {
    console.error("[email] LOOPS_API_KEY not set — skipping transactional send");
    return false;
  }
  const res = await fetch("https://app.loops.so/api/v1/transactional", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${apiKey}`,
    },
    body: JSON.stringify({ email: to, transactionalId, dataVariables }),
  });
  if (!res.ok) {
    const body = await res.text();
    console.error("[email] Loops transactional error", res.status, body);
    return false;
  }
  return true;
}

export async function sendAreaWatchUpdate({
  to,
  areaName,
  summary,
  details,
  areaUrl,
  unsubscribeUrl,
}: {
  to: string;
  areaName: string;
  summary: string;
  details: string;
  areaUrl: string;
  unsubscribeUrl: string;
}): Promise<void> {
  const transactionalId = process.env.LOOPS_AREA_WATCH_CHANGE_ID;
  if (!transactionalId) {
    throw new Error("[area-watch] LOOPS_AREA_WATCH_CHANGE_ID not set");
  }
  await sendLoopsTransactional(to, transactionalId, {
    areaName,
    summary,
    details,
    areaUrl,
    unsubscribeUrl,
  });
}

export async function sendFacilityWatchChange({
  to,
  facilityName,
  summary,
  details,
  facilityUrl,
  unsubscribeUrl,
}: {
  to: string;
  facilityName: string;
  summary: string;
  details: string;
  facilityUrl: string;
  unsubscribeUrl: string;
}): Promise<void> {
  const transactionalId = process.env.LOOPS_WATCH_CHANGE_ID;
  if (!transactionalId) {
    throw new Error("[facility-watch] LOOPS_WATCH_CHANGE_ID not set");
  }
  await sendLoopsTransactional(to, transactionalId, {
    facilityName,
    summary,
    details,
    facilityUrl,
    unsubscribeUrl,
  });
}

/** @deprecated Confirm flow removed — watchers are active on signup. */
export async function sendWatchConfirmation({
  to,
  facilityName,
  unsubscribeToken,
}: {
  to: string;
  facilityName: string;
  confirmationToken?: string;
  unsubscribeToken: string;
}): Promise<void> {
  await sendWatchWelcome({
    to,
    facilityName,
    unsubscribeToken,
    digest: null,
  });
}

/** Sent immediately on signup — welcome digest with current record snapshot. */
export async function sendWatchWelcome({
  to,
  facilityName,
  unsubscribeToken,
  digest,
}: {
  to: string;
  facilityName: string;
  unsubscribeToken: string;
  digest: WatchWelcomeDigest | null;
}): Promise<boolean> {
  const transactionalId =
    process.env.LOOPS_WATCH_WELCOME_ID ?? process.env.LOOPS_WATCH_CONFIRM_ID;

  if (!transactionalId) {
    console.error("[watch] LOOPS_WATCH_WELCOME_ID / LOOPS_WATCH_CONFIRM_ID not set — skipping email");
    return false;
  }

  const unsubscribeUrl = canonicalFor(`/watch/unsubscribe/${unsubscribeToken}`);

  const dataVariables: Record<string, string> = digest
    ? { ...digest }
    : {
        facilityName,
        facilityUrl: "",
        cityState: "",
        licenseNumber: "",
        recordSummary: `You're now watching ${facilityName}. We'll email you when an inspection is added, including a visit that adds no citation.`,
        lastActivityDate: "—",
        lastActivityType: "—",
        quietPeriodLine: "",
        recentEventsText: "",
        statsLine: "",
        severityRankLine: EMAIL_PEER_COMPARISON_LINE,
        whatWeWatch:
          "• A new inspection visit, including one that adds no citation\n• New violations or regulatory actions for this facility\n• License or memory-care endorsement status changes",
        unsubscribeUrl,
      };

  return sendLoopsTransactional(to, transactionalId, {
    ...dataVariables,
    unsubscribeUrl: dataVariables.unsubscribeUrl ?? unsubscribeUrl,
  });
}

/**
 * Records delivery email — same data as watch welcome, different copy.
 * Sent when a visitor converts on the "Get the full inspection record" offer.
 */
export async function sendRecordsEmail({
  to,
  digest,
  unsubscribeToken,
}: {
  to: string;
  digest: WatchWelcomeDigest | null;
  unsubscribeToken: string;
}): Promise<boolean> {
  const transactionalId = process.env.LOOPS_RECORDS_EMAIL_ID;
  if (!transactionalId) {
    console.error("[records-email] LOOPS_RECORDS_EMAIL_ID not set — skipping email");
    return false;
  }

  const unsubscribeUrl = canonicalFor(`/watch/unsubscribe/${unsubscribeToken}`);
  const vars: Record<string, string> = digest
    ? { ...digest, unsubscribeUrl }
    : { facilityName: "", facilityUrl: "", recordSummary: "", recentEventsText: "", severityRankLine: EMAIL_PEER_COMPARISON_LINE, quietPeriodLine: "", unsubscribeUrl };

  return sendLoopsTransactional(to, transactionalId, vars);
}

/**
 * Library email magnets — sends a specific checklist/guide based on the
 * magnet key. Template IDs live server-side in env vars; the client only
 * passes the magnet key string, never a template ID.
 *
 * Falls back silently when the env var is not yet set so the code ships
 * safely before Loops templates exist.
 */
export async function sendMagnetEmail({
  to,
  magnet,
}: {
  to: string;
  magnet: string;
}): Promise<boolean> {
  const MAGNET_ENV: Record<string, string> = {
    crisis_checklist: "LOOPS_MAGNET_CRISIS_ID",
    readiness_guide: "LOOPS_MAGNET_READINESS_ID",
    diagnosis_roadmap: "LOOPS_MAGNET_ROADMAP_ID",
    redflags_cheatsheet: "LOOPS_MAGNET_REDFLAGS_ID",
    tour_scoresheet: "LOOPS_MAGNET_SCORESHEET_ID",
    alw_checklist: "LOOPS_MAGNET_ALW_ID",
  };
  const envKey = MAGNET_ENV[magnet];
  if (!envKey) {
    console.error(`[magnet-email] unknown magnet key "${magnet}" — skipping`);
    return false;
  }
  const transactionalId = process.env[envKey];
  if (!transactionalId) {
    console.error(`[magnet-email] ${envKey} not set — checklist was promised and not sent`);
    return false;
  }
  return sendLoopsTransactional(to, transactionalId, {});
}

/**
 * Tour prep email — sends the facility-specific question checklist.
 * Sent when a visitor converts on the "Get a tour-prep pack" offer.
 */
export async function sendTourEmail({
  to,
  digest,
  unsubscribeToken,
}: {
  to: string;
  digest: TourEmailDigest;
  unsubscribeToken: string;
}): Promise<boolean> {
  const transactionalId = process.env.LOOPS_TOUR_EMAIL_ID;
  if (!transactionalId) {
    console.error("[tour-email] LOOPS_TOUR_EMAIL_ID not set — skipping email");
    return false;
  }

  const unsubscribeUrl = canonicalFor(`/watch/unsubscribe/${unsubscribeToken}`);

  return sendLoopsTransactional(to, transactionalId, { ...digest, unsubscribeUrl });
}
