/**
 * Public Supabase reads stop at 3 seconds inside Postgres (the anon role's
 * statement_timeout), but a stalled connection has no limit of its own. A cold
 * city hub such as /california/bonsall then waited until Vercel killed the
 * function at 60 seconds, and the visitor got a timeout page with nothing in
 * the logs. With this limit the read fails fast, supabase-js returns it as an
 * error, and the page takes its existing degraded path instead.
 */
export const PUBLIC_READ_TIMEOUT_MS = 10_000;

/**
 * Wrap fetch so every request aborts after `timeoutMs`. A signal the caller
 * already passed (for example supabase-js `.abortSignal()`) still works.
 * The base fetch is read at call time so Next's patched fetch is used.
 */
export function fetchWithTimeout(timeoutMs: number, baseFetch?: typeof fetch): typeof fetch {
  return (input, init) => {
    const timeout = AbortSignal.timeout(timeoutMs);
    const signal = init?.signal ? AbortSignal.any([init.signal, timeout]) : timeout;
    return (baseFetch ?? globalThis.fetch)(input, { ...init, signal });
  };
}
