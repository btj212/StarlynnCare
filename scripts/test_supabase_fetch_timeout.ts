/**
 * Public Supabase reads abort instead of hanging until Vercel's 60-second limit.
 * Run: npm run test:supabase-fetch-timeout
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { fetchWithTimeout, PUBLIC_READ_TIMEOUT_MS } from "../src/lib/supabase/fetchWithTimeout";

function hangingFetch(): typeof fetch {
  return (_input, init) =>
    new Promise<Response>((_resolve, reject) => {
      const signal = init?.signal;
      signal?.addEventListener("abort", () => reject(signal.reason), { once: true });
    });
}

async function main() {
  // AbortSignal.timeout uses an unref'd timer, so keep the process alive while it runs.
  const keepAlive = setInterval(() => {}, 1_000);
  // A stalled request rejects once the limit passes.
  const started = Date.now();
  const guard = new Promise<never>((_resolve, reject) =>
    setTimeout(() => reject(new Error("request still hanging after 2 seconds")), 2_000),
  );
  await assert.rejects(Promise.race([fetchWithTimeout(50, hangingFetch())("https://example.test"), guard]), (err: unknown) => {
    assert.equal((err as Error).name, "TimeoutError");
    return true;
  });
  assert.ok(Date.now() - started < 2_000, "the timeout fired well before the function limit");

  // A caller's own abort still wins.
  const caller = new AbortController();
  const pending = fetchWithTimeout(10_000, hangingFetch())("https://example.test", { signal: caller.signal });
  caller.abort(new Error("caller aborted"));
  await assert.rejects(pending, /caller aborted/);

  // A fast response passes through with the request options intact.
  let seenMethod: string | undefined;
  const ok = await fetchWithTimeout(1_000, async (_input, init) => {
    seenMethod = init?.method;
    assert.ok(init?.signal, "a signal is always attached");
    return new Response("ok");
  })("https://example.test", { method: "POST" });
  assert.equal(await ok.text(), "ok");
  assert.equal(seenMethod, "POST");

  // The limit sits above the anon statement timeout and well below Vercel's 60 seconds.
  assert.ok(PUBLIC_READ_TIMEOUT_MS > 3_000 && PUBLIC_READ_TIMEOUT_MS <= 20_000);

  // Both public clients use it.
  const server = readFileSync("src/lib/supabase/server.ts", "utf8");
  const uses = server.match(/global: \{ fetch: fetchWithTimeout\(PUBLIC_READ_TIMEOUT_MS\) \}/g) ?? [];
  assert.equal(uses.length, 2, "createPublicSupabaseClient and tryPublicSupabaseClient both set the timeout");

  clearInterval(keepAlive);
  console.log("supabase fetch timeout: ok");
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
