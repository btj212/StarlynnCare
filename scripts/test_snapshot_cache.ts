/**
 * Why this test exists:
 * A failed facility_snapshot used to become the page for an hour, because the
 * loader returned null and the ISR cache stored that render. The cache must
 * keep the last good snapshot, retry when it has nothing, and not share one
 * facility's snapshot with another. The city hub's metadata and page must
 * also share one read per request. React's cache() only does that for
 * primitive arguments, and only on the react-server build.
 *
 * Run: npm run test:snapshot-cache
 */
import assert from "node:assert/strict";
import * as React from "react";
import {
  DB_FAILURE_COOLDOWN_MS,
  dbCooldownOpen,
  readWithCooldown,
  resetDbCooldownForTests,
} from "../src/lib/cache/failureCooldown";
import { LruMap } from "../src/lib/cache/lruMap";
import { memoizeRequest } from "../src/lib/cache/requestMemo";
import {
  readWithStaleOnError,
  type CacheEntry,
} from "../src/lib/cache/staleOnError";
import { SNAPSHOT_MEMORY_CAP } from "../src/lib/facility/snapshotCache";
import {
  cityHubDegraded,
  takeExtraFacilityRows,
} from "../src/lib/city-hub/loadCityHubSource";

type Internals = {
  A: {
    getCacheForType: (resourceType: () => WeakMap<object, unknown>) => WeakMap<object, unknown>;
    cacheSignal: () => null;
  } | null;
};

const internals = (
  React as unknown as {
    __SERVER_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE?: Internals;
  }
).__SERVER_INTERNALS_DO_NOT_USE_OR_WARN_USERS_THEY_CANNOT_UPGRADE;

if (!internals) {
  throw new Error(
    "React.cache() is a no-op on the client build. Run this file with node --conditions=react-server so the server cache is the one under test.",
  );
}

const caches = new WeakMap<object, WeakMap<object, unknown>>();
internals.A = {
  getCacheForType(resourceType) {
    let entry = caches.get(resourceType);
    if (!entry) {
      entry = resourceType();
      caches.set(resourceType, entry);
    }
    return entry;
  },
  cacheSignal() {
    return null;
  },
};

const TTL = 86_400_000;

async function main(): Promise<void> {
async function read<T>(args: {
  key: string;
  now: number;
  store: Map<string, CacheEntry<T>>;
  load: () => Promise<T | null>;
}) {
  return readWithStaleOnError({ ...args, ttlMs: TTL });
}

// (a) An RPC error with nothing stored returns null and does not cache the failure.
{
  const store = new Map<string, CacheEntry<string>>();
  let calls = 0;
  const load = async () => {
    calls += 1;
    throw new Error("57014 canceling statement due to statement timeout");
  };
  const first = await read({ key: "fac-a", now: 0, store, load });
  assert.equal(first.value, null);
  assert.equal(first.servedStale, false);
  assert.equal(store.size, 0);
  const second = await read({ key: "fac-a", now: 1, store, load });
  assert.equal(second.value, null);
  assert.equal(calls, 2);
  assert.equal(store.size, 0);
}

// (b) A null payload is the same as an error: nothing is stored, so the next call retries.
{
  const store = new Map<string, CacheEntry<string>>();
  let calls = 0;
  const load = async () => {
    calls += 1;
    return null;
  };
  const first = await read({ key: "fac-b", now: 0, store, load });
  assert.equal(first.value, null);
  assert.equal(first.errorMessage, "no data");
  assert.equal(store.size, 0);
  await read({ key: "fac-b", now: 1, store, load });
  assert.equal(calls, 2);
}

// (c) After a good value, a timeout still returns it and leaves it cached.
{
  const store = new Map<string, CacheEntry<{ grade: string }>>();
  const good = { grade: "B" };
  let mode: "ok" | "fail" = "ok";
  const load = async () => {
    if (mode === "fail") throw new Error("timeout");
    return good;
  };
  const stored = await read({ key: "fac-c", now: 0, store, load });
  assert.deepEqual(stored.value, good);
  assert.equal(stored.servedStale, false);
  mode = "fail";
  const stale = await read({ key: "fac-c", now: TTL + 1, store, load });
  assert.deepEqual(stale.value, good);
  assert.equal(stale.servedStale, true);
  assert.equal(stale.errorMessage, "timeout");
  const entry = store.get("fac-c");
  assert.equal(entry?.storedAt, 0);
  assert.deepEqual(entry?.value, good);

  const stillStale = await read({ key: "fac-c", now: TTL + 2, store, load });
  assert.equal(stillStale.servedStale, true);
  assert.equal(store.get("fac-c")?.storedAt, 0);
}

// A null payload after a good value is also served stale, and the null is not stored.
{
  const store = new Map<string, CacheEntry<string>>();
  let payload: string | null = "kept";
  const load = async () => payload;
  await read({ key: "fac-null", now: 0, store, load });
  payload = null;
  const stale = await read({ key: "fac-null", now: TTL + 1, store, load });
  assert.equal(stale.value, "kept");
  assert.equal(stale.servedStale, true);
  assert.equal(store.get("fac-null")?.value, "kept");
}

// (d) A second call inside the TTL does not call the loader again.
{
  const store = new Map<string, CacheEntry<string>>();
  let calls = 0;
  const load = async () => {
    calls += 1;
    return "fresh";
  };
  await read({ key: "fac-d", now: 1_000, store, load });
  const again = await read({ key: "fac-d", now: 1_000 + TTL - 1, store, load });
  assert.equal(again.value, "fresh");
  assert.equal(again.servedStale, false);
  assert.equal(calls, 1);
}

// (e) Two facility ids do not share an entry.
{
  const store = new Map<string, CacheEntry<string>>();
  const loadFor = (id: string) => async () => id;
  const a = await read({ key: "fac-1", now: 0, store, load: loadFor("one") });
  const b = await read({ key: "fac-2", now: 0, store, load: loadFor("two") });
  assert.equal(a.value, "one");
  assert.equal(b.value, "two");
  assert.equal(store.size, 2);
}

// (f) The hub loader's memo runs the query once for the same URL slugs.
{
  let queries = 0;
  const loadCityHub = memoizeRequest(async (stateSlug: string, regionSlug: string) => {
    queries += 1;
    return `${stateSlug}/${regionSlug}`;
  });
  const metadata = await loadCityHub("california", "oakland");
  const page = await loadCityHub("california", "oakland");
  assert.equal(metadata, "california/oakland");
  assert.equal(page, metadata);
  assert.equal(queries, 1);

  await loadCityHub("california", "berkeley");
  assert.equal(queries, 2);
}

// Object arguments miss, which is why the facility profile cache takes strings.
{
  const { cache } = React;
  let calls = 0;
  const load = cache(async (params: { id: string }) => {
    calls += 1;
    return params.id;
  });
  await load({ id: "same" });
  await load({ id: "same" });
  assert.equal(calls, 2);
}

// The in-process snapshot map drops the oldest id once it is past the cap.
{
  assert.equal(SNAPSHOT_MEMORY_CAP, 2_000);
  const lru = new LruMap<string, number>(3);
  lru.set("a", 1);
  lru.set("b", 2);
  lru.set("c", 3);
  assert.equal(lru.get("a"), 1);
  lru.set("d", 4);
  assert.equal(lru.get("b"), undefined);
  assert.equal(lru.get("a"), 1);
  assert.equal(lru.get("d"), 4);
  assert.equal(lru.size, 3);

  const capped = new LruMap<string, number>(SNAPSHOT_MEMORY_CAP);
  for (let i = 0; i < SNAPSHOT_MEMORY_CAP + 1; i += 1) capped.set(`id-${i}`, i);
  assert.equal(capped.size, SNAPSHOT_MEMORY_CAP);
  assert.equal(capped.get("id-0"), undefined);
  assert.equal(capped.get(`id-${SNAPSHOT_MEMORY_CAP}`), SNAPSHOT_MEMORY_CAP);
}

// A failed database read skips the next call until the cooldown ends.
// `clock` is the fake timer: nothing waits on the wall clock.
{
  resetDbCooldownForTests();
  let clock = 0;
  let calls = 0;
  const load = async () => {
    calls += 1;
    return null as string | null;
  };
  const first = await readWithCooldown({
    now: clock,
    load,
    fallback: () => "stale",
    ok: (value) => value != null,
  });
  assert.equal(first.skipped, false);
  assert.equal(first.value, null);
  assert.equal(calls, 1);
  assert.equal(dbCooldownOpen(clock), true);

  clock += 1_000;
  const skipped = await readWithCooldown({
    now: clock,
    load,
    fallback: () => "stale",
    ok: (value) => value != null,
  });
  assert.equal(skipped.skipped, true);
  assert.equal(skipped.value, "stale");
  assert.equal(calls, 1);
  assert.equal(dbCooldownOpen(clock + DB_FAILURE_COOLDOWN_MS - 1_001), true);

  clock += DB_FAILURE_COOLDOWN_MS;
  const resumed = await readWithCooldown({
    now: clock,
    load: async () => {
      calls += 1;
      return "ok";
    },
    fallback: () => "stale",
    ok: (value) => value != null,
  });
  assert.equal(resumed.skipped, false);
  assert.equal(resumed.value, "ok");
  assert.equal(calls, 2);
  assert.equal(dbCooldownOpen(clock), false);
  resetDbCooldownForTests();
}

// A Pennsylvania or Washington extra-query error is a degraded hub, and its rows are not merged.
{
  const taken = takeExtraFacilityRows({
    data: [{ id: "partial" }],
    error: { message: "statement timeout" },
  });
  assert.deepEqual(taken.rows, []);
  assert.equal(taken.error, "statement timeout");
  assert.equal(
    cityHubDegraded({
      facilityError: null,
      extraError: taken.error,
      inspectionError: null,
      deficiencyError: null,
    }),
    true,
  );
  const ok = takeExtraFacilityRows({ data: [], error: null });
  assert.equal(ok.error, null);
  assert.equal(
    cityHubDegraded({
      facilityError: null,
      extraError: null,
      inspectionError: null,
      deficiencyError: null,
    }),
    false,
  );
}

console.log("test_snapshot_cache: ok");
}

void main();
