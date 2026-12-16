import { createHmac, timingSafeEqual } from "node:crypto";

/** Loops rejects deliveries older than this, and so do we. */
const TOLERANCE_SECONDS = 300;

export type LoopsSignatureResult =
  | { ok: true }
  | { ok: false; reason: "missing_secret" | "missing_headers" | "invalid_timestamp" | "invalid_signature" };

/**
 * Checks a Loops webhook (Standard Webhooks format, per loops.so/docs/webhooks).
 * The signed string is `${id}.${timestamp}.${rawBody}`, HMAC-SHA256 with the
 * base64 key after `whsec_`. The header can carry several `v1,<sig>` entries
 * while a secret is being rolled.
 */
export function verifyLoopsSignature(input: {
  rawBody: string;
  id: string | null;
  timestamp: string | null;
  signature: string | null;
  secret: string | undefined;
  nowSeconds?: number;
}): LoopsSignatureResult {
  if (!input.secret) return { ok: false, reason: "missing_secret" };
  if (!input.id || !input.timestamp || !input.signature) return { ok: false, reason: "missing_headers" };

  const ts = Number(input.timestamp);
  const now = input.nowSeconds ?? Math.floor(Date.now() / 1000);
  if (!Number.isFinite(ts) || Math.abs(now - ts) > TOLERANCE_SECONDS) {
    return { ok: false, reason: "invalid_timestamp" };
  }

  const key = Buffer.from(input.secret.replace(/^whsec_/, ""), "base64");
  const expected = createHmac("sha256", key)
    .update(`${input.id}.${input.timestamp}.${input.rawBody}`)
    .digest();

  for (const entry of input.signature.split(/\s+/)) {
    const comma = entry.indexOf(",");
    if (comma < 0 || entry.slice(0, comma) !== "v1") continue;
    const given = Buffer.from(entry.slice(comma + 1), "base64");
    if (given.length === expected.length && timingSafeEqual(given, expected)) return { ok: true };
  }
  return { ok: false, reason: "invalid_signature" };
}
