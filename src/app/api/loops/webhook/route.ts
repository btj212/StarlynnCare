import { NextRequest, NextResponse } from "next/server";
import { verifyLoopsSignature } from "@/lib/loops/webhookSignature";
import { handleLoopsEvent, type LoopsWebhookEvent } from "@/lib/loops/emailEvents";

export const runtime = "nodejs";

/**
 * Loops delivery events. Set in Loops: Settings > Webhooks, endpoint
 * https://www.starlynncare.com/api/loops/webhook, events email.hardBounced,
 * email.softBounced, email.spamReported and contact.unsubscribed.
 * Signing secret: LOOPS_WEBHOOK_SECRET.
 */
export async function POST(req: NextRequest) {
  const rawBody = await req.text();
  const check = verifyLoopsSignature({
    rawBody,
    id: req.headers.get("webhook-id"),
    timestamp: req.headers.get("webhook-timestamp"),
    signature: req.headers.get("webhook-signature"),
    secret: process.env.LOOPS_WEBHOOK_SECRET,
  });
  if (!check.ok) {
    if (check.reason === "missing_secret") {
      console.error("[loops-webhook] LOOPS_WEBHOOK_SECRET not set");
      return NextResponse.json({ error: "not configured" }, { status: 500 });
    }
    const status = check.reason === "missing_headers" ? 400 : 401;
    return NextResponse.json({ error: check.reason }, { status });
  }

  let event: LoopsWebhookEvent;
  try {
    event = JSON.parse(rawBody) as LoopsWebhookEvent;
  } catch {
    return NextResponse.json({ error: "invalid body" }, { status: 400 });
  }
  if (typeof event.eventName !== "string") {
    return NextResponse.json({ error: "invalid body" }, { status: 400 });
  }
  if (event.eventName === "testing.testEvent") {
    return NextResponse.json({ ok: true, test: true });
  }

  try {
    // A non-2xx makes Loops retry (up to 8 times over about 28 hours).
    const result = await handleLoopsEvent(req.headers.get("webhook-id") as string, event);
    return NextResponse.json({ ok: true, ...result });
  } catch (err) {
    console.error("[loops-webhook]", err);
    return NextResponse.json({ error: "processing failed" }, { status: 500 });
  }
}
