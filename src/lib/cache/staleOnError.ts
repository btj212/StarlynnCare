/**
 * Last-good cache for a read that can fail.
 *
 * A fresh value is stored with the time it arrived. A later read inside the
 * TTL returns that value and does not call the loader. A loader that throws
 * or returns null is not stored: the previous value stays, even after the
 * TTL, and the caller is told it was served stale. With no previous value
 * the result is null, so the next call tries the loader again.
 *
 * This is the contract the facility snapshot uses. Next's data cache is a
 * thin wrapper around it and is not required for the contract to hold.
 */

export type CacheEntry<T> = {
  value: T;
  storedAt: number;
};

export type StaleRead<T> = {
  value: T | null;
  /** True only when a failed fresh read returned an older stored value. */
  servedStale: boolean;
  /** Set when the fresh load threw or returned null. Null on a stored hit. */
  errorMessage: string | null;
};

export async function readWithStaleOnError<T>(args: {
  key: string;
  ttlMs: number;
  now: number;
  store: {
    get(key: string): CacheEntry<T> | undefined;
    set(key: string, value: CacheEntry<T>): unknown;
  };
  load: () => Promise<T | null>;
}): Promise<StaleRead<T>> {
  const cached = args.store.get(args.key);
  if (cached && args.now - cached.storedAt < args.ttlMs) {
    return { value: cached.value, servedStale: false, errorMessage: null };
  }

  let fresh: T | null;
  let errorMessage: string | null = null;
  try {
    fresh = await args.load();
    if (fresh == null) errorMessage = "no data";
  } catch (err) {
    fresh = null;
    errorMessage = err instanceof Error ? err.message : String(err);
  }

  if (fresh != null) {
    args.store.set(args.key, { value: fresh, storedAt: args.now });
    return { value: fresh, servedStale: false, errorMessage: null };
  }

  // Leave the previous entry untouched, including its storedAt, so the next
  // call still retries instead of treating the failure as a fresh write.
  if (cached) {
    return { value: cached.value, servedStale: true, errorMessage };
  }
  return { value: null, servedStale: false, errorMessage };
}
