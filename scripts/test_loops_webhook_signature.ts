/**
 * Why these checks exist:
 * /api/loops/webhook marks customers' emails as bounced and flags their
 * commitments for review. A forged request must not be able to do that, and
 * a real Loops request must not be rejected, or bounces go unseen again
 * (2026-12-16: a records email to a dead mailbox showed as "sent").
 *
 * Run: npx tsx scripts/test_loops_webhook_signature.ts
 */
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { verifyLoopsSignature } from "../src/lib/loops/webhookSignature";

// Standard Webhooks reference vector (Loops uses this scheme).
const vector = {
  secret: "whsec_MfKQ9r8GKYqrTwjUPD8ILPZIo2LaLaSw",
  id: "msg_p5jXN8AQM9LWM0D4loKWxJek",
  timestamp: "1614265330",
  rawBody: '{"test": 2432232314}',
  signature: "v1,g0hM9SsE+OTPJTGt/tmIKtSyZlE3uFJELVlNIOLJ1OE=",
};
const now = 1614265330;

assert.deepEqual(verifyLoopsSignature({ ...vector, nowSeconds: now }), { ok: true }, "reference vector must verify");

// A changed body is a forgery.
assert.deepEqual(
  verifyLoopsSignature({ ...vector, rawBody: '{"test": 1}', nowSeconds: now }),
  { ok: false, reason: "invalid_signature" },
);

// A replay older than five minutes is refused.
assert.deepEqual(
  verifyLoopsSignature({ ...vector, nowSeconds: now + 301 }),
  { ok: false, reason: "invalid_timestamp" },
);

// During a secret roll Loops sends two signatures; either one is enough.
assert.deepEqual(
  verifyLoopsSignature({ ...vector, signature: `v1,AAAA ${vector.signature}`, nowSeconds: now }),
  { ok: true },
);

// Only v1 entries count.
assert.deepEqual(
  verifyLoopsSignature({ ...vector, signature: vector.signature.replace("v1,", "v2,"), nowSeconds: now }),
  { ok: false, reason: "invalid_signature" },
);

// No secret configured must fail closed, not open.
assert.deepEqual(
  verifyLoopsSignature({ ...vector, secret: undefined, nowSeconds: now }),
  { ok: false, reason: "missing_secret" },
);
assert.deepEqual(
  verifyLoopsSignature({ ...vector, id: null, nowSeconds: now }),
  { ok: false, reason: "missing_headers" },
);

// A secret given without the whsec_ prefix still works.
const bare = vector.secret.replace("whsec_", "");
const sig = createHmac("sha256", Buffer.from(bare, "base64"))
  .update(`${vector.id}.${vector.timestamp}.${vector.rawBody}`)
  .digest("base64");
assert.deepEqual(verifyLoopsSignature({ ...vector, secret: bare, signature: `v1,${sig}`, nowSeconds: now }), { ok: true });

console.log("loops webhook signature: all checks passed");
