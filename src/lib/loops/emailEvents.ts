import { getServiceClient } from "@/lib/supabase/server";
import { sendAdminAlert } from "@/lib/email/adminAlert";

/** Sends to a dead mailbox within this window before the bounce are marked bounced. */
const BOUNCE_LOOKBACK_HOURS = 72;

export interface LoopsWebhookEvent {
  eventName: string;
  eventTime?: number;
  sourceType?: string;
  campaignId?: string;
  transactionalId?: string;
  loopId?: string;
  email?: { id?: string; emailMessageId?: string; subject?: string };
  contactIdentity?: { id?: string; email?: string; userId?: string | null };
  contact?: { email?: string };
}

export interface HandledEvent {
  duplicate: boolean;
  watchersMarked: number;
  deliveriesMarked: number;
}

function eventEmail(event: LoopsWebhookEvent): string | null {
  const raw = event.contactIdentity?.email ?? event.contact?.email;
  return raw ? raw.trim().toLowerCase() : null;
}

/** Escapes LIKE wildcards so an address with "_" matches only itself. */
function exactIlike(value: string): string {
  return value.replace(/[\\%_]/g, (c) => `\\${c}`);
}

/**
 * Stores every Loops event once (keyed by Webhook-Id). A hard bounce also marks
 * the address's watcher rows, the deliveries sent to it in the last 72 hours,
 * and those deliveries' commitments as needing review, then alerts the admin.
 */
export async function handleLoopsEvent(webhookId: string, event: LoopsWebhookEvent): Promise<HandledEvent> {
  const supabase = getServiceClient();
  const email = eventEmail(event);
  const eventTime = event.eventTime ? new Date(event.eventTime * 1000) : new Date();

  const { error: insertError } = await supabase.from("email_events").insert({
    webhook_id: webhookId,
    event_name: event.eventName,
    email,
    source_type: event.sourceType ?? null,
    source_id: event.transactionalId ?? event.campaignId ?? event.loopId ?? null,
    email_subject: event.email?.subject ?? null,
    event_time: eventTime.toISOString(),
    payload: event,
  });
  if (insertError) {
    if (insertError.code === "23505") return { duplicate: true, watchersMarked: 0, deliveriesMarked: 0 };
    throw new Error(`[loops-webhook] insert failed: ${insertError.message}`);
  }

  if (event.eventName !== "email.hardBounced" || !email) {
    return { duplicate: false, watchersMarked: 0, deliveriesMarked: 0 };
  }

  const { data: watchers, error: watcherError } = await supabase
    .from("facility_watchers")
    .update({ bounced_at: eventTime.toISOString() })
    .ilike("email", exactIlike(email))
    .is("bounced_at", null)
    .select("id");
  if (watcherError) throw new Error(`[loops-webhook] watcher update failed: ${watcherError.message}`);

  const { data: commitments, error: commitmentError } = await supabase
    .from("customer_commitments")
    .select("id, product, metadata")
    .eq("email", email);
  if (commitmentError) throw new Error(`[loops-webhook] commitment read failed: ${commitmentError.message}`);

  const since = new Date(eventTime.getTime() - BOUNCE_LOOKBACK_HOURS * 3600 * 1000).toISOString();
  const ids = (commitments ?? []).map((c) => c.id as string);
  let bounced: { id: string; commitment_id: string; template_key: string | null }[] = [];
  if (ids.length) {
    const { data, error } = await supabase
      .from("customer_deliveries")
      .update({ status: "bounced", error: `hard bounce: ${event.email?.subject ?? "unknown subject"}` })
      .in("commitment_id", ids)
      .eq("status", "sent")
      .gte("sent_at", since)
      .lte("sent_at", eventTime.toISOString())
      .select("id, commitment_id, template_key");
    if (error) throw new Error(`[loops-webhook] delivery update failed: ${error.message}`);
    bounced = data ?? [];
  }

  const affected = new Set(bounced.map((d) => d.commitment_id));
  for (const c of commitments ?? []) {
    if (!affected.has(c.id as string)) continue;
    const metadata = { ...((c.metadata as Record<string, unknown>) ?? {}), bounced_at: eventTime.toISOString() };
    const { error } = await supabase
      .from("customer_commitments")
      .update({ status: "needs_review", metadata, updated_at: new Date().toISOString() })
      .eq("id", c.id);
    if (error) throw new Error(`[loops-webhook] commitment update failed: ${error.message}`);
  }

  try {
    await sendAdminAlert({
      eventType: "email_bounce",
      email,
      summary: `Hard bounce: ${event.email?.subject ?? "email"} never reached ${email}`,
      details: [
        `Source: ${event.sourceType ?? "unknown"} ${event.transactionalId ?? event.campaignId ?? event.loopId ?? ""}`.trim(),
        `Watcher rows marked: ${watchers?.length ?? 0}`,
        `Deliveries marked bounced: ${bounced.length} (${bounced.map((d) => d.template_key ?? "untitled").join(", ") || "none"})`,
        "Loops has unsubscribed this address. Do not count it as a customer.",
      ].join("\n"),
      submittedAt: eventTime.toISOString(),
    });
  } catch (err) {
    console.error("[loops-webhook] admin alert failed", err);
  }

  return { duplicate: false, watchersMarked: watchers?.length ?? 0, deliveriesMarked: bounced.length };
}
