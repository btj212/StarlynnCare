import { NextRequest, NextResponse } from "next/server";
import { getServiceClient } from "@/lib/supabase/server";
import { buildRecordsEmailDigest } from "@/lib/email/buildRecordsEmailDigest";
import { sendWatchWelcome, sendRecordsEmail, sendTourEmail } from "@/lib/email/watch";
import { buildWatchWelcomeDigest } from "@/lib/watch/buildWatchWelcomeDigest";
import { buildTourEmailDigest } from "@/lib/email/buildTourEmailDigest";
import { recordSubmission } from "@/lib/submissions/recordSubmission";
import {
  commitmentIdempotencyKey,
  recordCustomerDelivery,
  registerCustomerCommitment,
} from "@/lib/customers/commitments";
import { addCalendarDays, requestWindowKey } from "@/lib/customers/sla";
import { readAttribution } from "@/lib/customers/attribution";
import { rateLimit, clientIp } from "@/lib/security/rateLimit";
import { HONEYPOT_FIELD, HONEYPOT_TS_FIELD, looksLikeBot } from "@/lib/security/honeypot";
import { isValidEmail } from "@/lib/security/email";
import { isWatchStateEligible } from "@/lib/facility-watch/paidConfig";

/**
 * Retired free Facility Watch enrollment sources. Ongoing alerts now start
 * from a records request when the family leaves the box checked.
 * Existing facility_watchers rows remain eligible for dispatch.
 */
const RETIRED_FREE_WATCH_SOURCES = new Set([
  "inline_strip",
  "sticky_bar",
  "modal",
  "offer_watch",
  "facility_hero",
  "facility_watch",
]);

/** One-time email products that may still write a facility_watchers row. */
const ONE_TIME_EMAIL_SOURCES = new Set([
  "offer_records",
  "offer_tour",
  "records_pull_interest",
  "report_waitlist",
]);

/** A checked box on these sources can start free inspection alerts. */
const RECORDS_ALERT_SOURCES = new Set(["offer_records", "records_pull_interest"]);

export async function POST(req: NextRequest) {
  const limit = await rateLimit(`watch:${clientIp(req)}`, 5, 10 * 60);
  if (!limit.allowed) {
    return NextResponse.json(
      { error: "Too many requests. Please try again later." },
      { status: 429 },
    );
  }

  let body: {
    email?: string;
    facilityId?: string;
    facilityName?: string;
    source?: string;
    intent?: string;
    alerts?: boolean;
    [HONEYPOT_FIELD]?: unknown;
    [HONEYPOT_TS_FIELD]?: unknown;
  };
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "Invalid JSON" }, { status: 400 });
  }

  // Honeypot + timing trap. Return 200 so bots don't learn they were blocked.
  if (looksLikeBot(body[HONEYPOT_FIELD], body[HONEYPOT_TS_FIELD])) {
    return NextResponse.json({ ok: true });
  }

  const { email, facilityId, facilityName, source, intent } = body;

  if (!email || !facilityId || !facilityName) {
    return NextResponse.json({ error: "Missing required fields" }, { status: 400 });
  }

  if (!isValidEmail(email)) {
    return NextResponse.json({ error: "Invalid email" }, { status: 400 });
  }

  const offerSource = source ?? "facility_hero";

  if (RETIRED_FREE_WATCH_SOURCES.has(offerSource) || !ONE_TIME_EMAIL_SOURCES.has(offerSource)) {
    return NextResponse.json(
      {
        error:
          "That signup is closed. Request the full record on the facility page to get updates.",
      },
      { status: 410 },
    );
  }

  // Sanitise intent to the three known values
  const safeIntent =
    intent === "research" || intent === "touring" || intent === "resident"
      ? intent
      : undefined;

  const journeyStage =
    safeIntent === "resident"
      ? "resident"
      : safeIntent === "touring"
        ? "decision"
        : "search";
  const normalizedEmail = email.trim().toLowerCase();

  const userGroup = offerSource === "offer_tour" ? "offer_tour" : "offer_records";
  const product = offerSource === "offer_tour" ? "tour_pack" : "records_email";
  const followUpDays = product === "tour_pack" ? 3 : 7;

  const supabase = getServiceClient();
  const confirmedAt = new Date().toISOString();

  const { data: facilityRow } = await supabase
    .from("facilities")
    .select("state_code")
    .eq("id", facilityId)
    .maybeSingle();
  const stateCode =
    facilityRow && typeof facilityRow.state_code === "string" ? facilityRow.state_code : null;

  const { data: existingWatcher } = await supabase
    .from("facility_watchers")
    .select("alerts_eligible")
    .eq("email", normalizedEmail)
    .eq("facility_id", facilityId)
    .maybeSingle();
  const alreadyEligible = existingWatcher?.alerts_eligible === true;
  const grantAlerts =
    body.alerts === true &&
    RECORDS_ALERT_SOURCES.has(offerSource) &&
    isWatchStateEligible(stateCode);
  // A later one-time request must not turn an existing watch off.
  const alertsEligible = alreadyEligible || grantAlerts;

  const { data, error } = await supabase
    .from("facility_watchers")
    .upsert(
      {
        email: normalizedEmail,
        facility_id: facilityId,
        source: offerSource,
        confirmed_at: confirmedAt,
        alerts_eligible: alertsEligible,
        ...(alreadyEligible
          ? {}
          : { baseline_at: confirmedAt, last_successful_scan_at: null }),
        ...(safeIntent ? { intent: safeIntent } : {}),
      },
      { onConflict: "email,facility_id", ignoreDuplicates: false },
    )
    .select("unsubscribe_token")
    .single();

  if (error) {
    console.error("[watch] insert error:", error.message);
    return NextResponse.json({ error: "Could not save watch" }, { status: 500 });
  }

  const registered = await registerCustomerCommitment({
    email: normalizedEmail,
    product,
    subjectKey: facilityId,
    source: offerSource,
    status: "open",
    stage: "asset_pending",
    dueAt: new Date().toISOString(),
    followUpDueAt: addCalendarDays(new Date(), followUpDays).toISOString(),
    facilityId,
    metadata: readAttribution(body),
    contact: {
      email: normalizedEmail,
      userGroup,
      source: offerSource,
      facilityName,
      facilityId,
      journeyStage,
      ...(safeIntent ? { watchIntent: safeIntent } : {}),
    },
  });

  if (grantAlerts) {
    await registerCustomerCommitment({
      email: normalizedEmail,
      product: "facility_watch",
      subjectKey: facilityId,
      source: offerSource,
      status: "active",
      facilityId,
      metadata: { alerts: true },
      contact: {
        email: normalizedEmail,
        userGroup: "facility_watch",
        source: offerSource,
        facilityName,
        facilityId,
        journeyStage,
      },
    });
  }

  let sent = false;
  try {
    if (offerSource === "offer_records" || offerSource === "records_pull_interest") {
      const digest = await buildRecordsEmailDigest(
        facilityId,
        data.unsubscribe_token,
        alertsEligible,
      );
      if (digest) {
        sent = await sendRecordsEmail({
          to: normalizedEmail,
          digest,
          unsubscribeToken: data.unsubscribe_token,
        });
      }
    } else if (offerSource === "offer_tour") {
      const tourDigest = await buildTourEmailDigest(facilityId, data.unsubscribe_token);
      if (tourDigest) {
        sent = await sendTourEmail({
          to: normalizedEmail,
          digest: tourDigest,
          unsubscribeToken: data.unsubscribe_token,
        });
      } else {
        sent = await sendWatchWelcome({
          to: normalizedEmail,
          facilityName,
          unsubscribeToken: data.unsubscribe_token,
          digest: await buildWatchWelcomeDigest(facilityId, data.unsubscribe_token),
        });
      }
    } else {
      sent = await sendWatchWelcome({
        to: normalizedEmail,
        facilityName,
        unsubscribeToken: data.unsubscribe_token,
        digest: await buildWatchWelcomeDigest(facilityId, data.unsubscribe_token),
      });
    }
  } catch (emailErr) {
    console.error("[watch] email error:", emailErr);
  }

  await recordCustomerDelivery({
    commitmentId: registered.commitmentId,
    idempotencyKey: commitmentIdempotencyKey([
      "asset",
      product,
      facilityId,
      normalizedEmail,
      requestWindowKey(),
    ]),
    kind: "asset",
    status: sent ? "sent" : "failed",
    templateKey: product,
    fulfills: sent,
    error: sent ? undefined : "transactional_not_sent",
  });

  recordSubmission({
    type: "facility_watch",
    email: normalizedEmail,
    source: offerSource,
    facilityId,
    summary: `${facilityName} · ${offerSource}${safeIntent ? ` · ${safeIntent}` : ""}`,
    payload: {
      facilityName,
      facilityId,
      alertsEligible,
      ...(safeIntent ? { intent: safeIntent } : {}),
    },
  }).catch((err) => console.error("[watch] recordSubmission failed:", err));

  return NextResponse.json({ ok: true });
}
