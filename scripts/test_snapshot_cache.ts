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
  tripDbCooldown,
} from "../src/lib/cache/failureCooldown";
import { LruMap } from "../src/lib/cache/lruMap";
import { memoizeRequest } from "../src/lib/cache/requestMemo";
import {
  readWithStaleOnError,
  type CacheEntry,
} from "../src/lib/cache/staleOnError";
import { SNAPSHOT_MEMORY_CAP } from "../src/lib/facility/snapshotCache";
import type { InspectionReadClient } from "../src/lib/facility/loadFacilityProfile";
import {
  INSPECTION_RECORDS_UNAVAILABLE,
  citationSectionText,
  facilityMetadataRobots,
  profileSkipsStoredPage,
  unavailableCityHubTitle,
} from "../src/lib/facility/recordAvailability";
import { TEXAS_RECENT_RESULTS } from "../src/lib/facility/texasRecord";
import { todayIsoDate } from "../src/lib/data/inspectionDates";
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

// A failed inspection or citation read is not a zero, including for a Texas home.
// Each named read fails on its own. The view model must not print a count or a clean record,
// and the page path must call connection() (profileSkipsStoredPage).
{
  const { readInspectionBundle } = await import("../src/lib/facility/loadFacilityProfile");
  const today = todayIsoDate();
  const forbidden =
    /0 citations|no findings|clean record|no deficiencies|No inspection data|Texas Health|not published/i;

  type Fixture = "window" | "older" | "substantiated" | "later" | "span";
  const cases: Array<{ read: string; fixture: Fixture }> = [
    { read: "light-list", fixture: "window" },
    { read: "inspection-count", fixture: "window" },
    { read: "deficiency-count", fixture: "window" },
    { read: "older-citation-date", fixture: "older" },
    { read: "earliest-inspection", fixture: "span" },
    { read: "substantiated-rows", fixture: "substantiated" },
    { read: "deficiency-rows", fixture: "window" },
    { read: "inspection-page", fixture: "window" },
    { read: "later-inspection-page", fixture: "later" },
    { read: "hidden-year-span", fixture: "span" },
  ];

  function lightRow(id: string, date: string, complaint = false) {
    return {
      id,
      inspection_date: date,
      inspection_type: complaint ? "complaint" : "routine",
      is_complaint: complaint,
      source_url: null,
      source_event_id: null,
      total_deficiency_count: 1,
      outcome: complaint ? "Substantiated" : null,
      co_event_id: null,
      inspection_type_raw: null,
      survey_category: null,
      survey_subtype: null,
    };
  }

  function rowsFor(fixture: Fixture) {
    if (fixture === "older") return [lightRow("old-1", "2001-01-15")];
    if (fixture === "substantiated") return [lightRow("sub-1", today, true)];
    if (fixture === "later") {
      return Array.from({ length: 26 }, (_, i) => lightRow(`later-${i}`, today));
    }
    if (fixture === "span") {
      return Array.from({ length: 500 }, (_, i) => lightRow(`span-${i}`, today));
    }
    return [lightRow("win-1", today)];
  }

  function fakeClient(fail: string | null, fixture: Fixture): InspectionReadClient & { calls: number } {
    const client = {
      calls: 0,
      from(table: string) {
        client.calls += 1;
        const state = {
          table,
          select: "",
          head: false,
          usedIn: false,
          gte: false,
        };
        const builder = {
          select(columns: string, options?: { head?: boolean }) {
            state.select = columns;
            state.head = Boolean(options?.head);
            return builder;
          },
          eq() { return builder; },
          lte() { return builder; },
          gte() { state.gte = true; return builder; },
          lt() { return builder; },
          not() { return builder; },
          in() { state.usedIn = true; return builder; },
          or() { return builder; },
          order() { return builder; },
          limit() { return builder; },
          range() { return builder; },
          then(resolve: (value: { data: unknown; error: { message: string } | null; count: number | null }) => unknown, reject?: (err: unknown) => unknown) {
            const name = classify(state, fixture);
            const failed = fail != null && name === fail;
            const result = failed
              ? { data: null, error: { message: "statement timeout" }, count: null }
              : success(state, fixture, name);
            return Promise.resolve(result).then(resolve, reject);
          },
        };
        return builder;
      },
    };
    return client;
  }

  function classify(
    state: { table: string; select: string; head: boolean; usedIn: boolean },
    fixture: Fixture,
  ): string {
    if (state.select.includes("oldest:")) return "hidden-year-span";
    if (state.select === "inspection_date") return "earliest-inspection";
    if (state.head && state.table === "inspections") return "inspection-count";
    if (state.head && state.table === "deficiencies") return "deficiency-count";
    if (state.table === "inspections" && state.select.includes("narrative_summary") && state.usedIn) {
      return "later-inspection-page";
    }
    if (state.table === "inspections" && state.select.includes("narrative_summary")) return "inspection-page";
    if (state.table === "inspections") return "light-list";
    if (state.select === "inspection_id, code") {
      return fixture === "older" ? "older-citation-date" : "substantiated-rows";
    }
    return "deficiency-rows";
  }

  function success(
    state: { table: string; select: string; head: boolean; gte: boolean },
    fixture: Fixture,
    name: string,
  ): { data: unknown; error: null; count: number | null } {
    if (name === "light-list") return { data: rowsFor(fixture), error: null, count: null };
    if (name === "inspection-count") {
      const count = fixture === "span" ? (state.gte ? 500 : 600) : 1;
      return { data: null, error: null, count };
    }
    if (name === "deficiency-count") {
      const count = fixture === "span" || fixture === "substantiated" ? 0 : 1;
      return { data: null, error: null, count };
    }
    if (name === "inspection-page" || name === "later-inspection-page") {
      return {
        data: [{
          id: "page-1",
          inspection_date: today,
          inspection_type: "routine",
          is_complaint: false,
          complaint_id: null,
          total_deficiency_count: 1,
          narrative_summary: null,
          source_url: null,
          source_event_id: null,
          source_agency: null,
          raw_data: null,
        }],
        error: null,
        count: null,
      };
    }
    if (name === "earliest-inspection") {
      return { data: [{ inspection_date: "2001-01-15" }], error: null, count: null };
    }
    if (name === "hidden-year-span") {
      return { data: [{ oldest: "2001-01-15", newest: "2010-06-01" }], error: null, count: null };
    }
    return { data: [], error: null, count: null };
  }

  function shownForTexasFailure() {
    return citationSectionText({
      degraded: true,
      stateCode: "TX",
      regulatorAbbr: "HHSC",
      windowCount: 0,
      inspectionCount: 0,
      heldCount: 0,
      olderCitation: false,
      lastCitationDate: null,
      earliestInspectionDate: null,
      inspectionRows: 2,
    });
  }

  const wouldHaveBeenTexas = citationSectionText({
    degraded: false,
    stateCode: "TX",
    regulatorAbbr: "HHSC",
    windowCount: 0,
    inspectionCount: 0,
    heldCount: 0,
    olderCitation: false,
    lastCitationDate: null,
    earliestInspectionDate: null,
    inspectionRows: 2,
  });
  assert.equal(wouldHaveBeenTexas, TEXAS_RECENT_RESULTS);

  for (const { read, fixture } of cases) {
    resetDbCooldownForTests();
    const client = fakeClient(read, fixture);
    const bundle = await readInspectionBundle(client, "facility-1", "summary");
    assert.equal(bundle.degradedReasons.length > 0, true, read);
    assert.equal(bundle.degradedReasons[0]?.startsWith(`${read}:`), true, bundle.degradedReasons.join(" | "));
    const shown = shownForTexasFailure();
    assert.equal(shown, INSPECTION_RECORDS_UNAVAILABLE, read);
    assert.equal(forbidden.test(shown), false, shown);
    assert.equal(
      profileSkipsStoredPage({ snapshot: { grade: "cached" }, degraded: true }),
      true,
      read,
    );
    console.log(`profile read ${read} (TX): degraded, notice only, connection()`);
  }

  resetDbCooldownForTests();
  tripDbCooldown(Date.now(), "profile");
  const cooled = fakeClient(null, "window");
  const skipped = await readInspectionBundle(cooled, "facility-1", "summary");
  assert.equal(cooled.calls, 0);
  assert.equal(skipped.degradedReasons[0], "database cooldown");
  assert.equal(shownForTexasFailure(), INSPECTION_RECORDS_UNAVAILABLE);
  assert.equal(
    profileSkipsStoredPage({ snapshot: { grade: "cached" }, degraded: true }),
    true,
  );
  console.log("profile read database cooldown (TX): degraded, notice only, connection()");

  resetDbCooldownForTests();
  const loaded = await readInspectionBundle(fakeClient(null, "window"), "facility-1", "summary");
  assert.deepEqual(loaded.degradedReasons, []);
  assert.equal(loaded.windowInspections, 1);
  const realText = citationSectionText({
    degraded: false,
    stateCode: "CA",
    regulatorAbbr: "CDSS",
    windowCount: loaded.windowDeficiencies,
    inspectionCount: loaded.windowInspections,
    heldCount: loaded.allTimeDeficiencies,
    olderCitation: false,
    lastCitationDate: null,
    earliestInspectionDate: null,
    inspectionRows: loaded.allTimeInspections,
  });
  assert.equal(realText.includes("1 citation"), true, realText);
  assert.equal(
    profileSkipsStoredPage({ snapshot: { grade: "cached" }, degraded: false }),
    false,
  );

  const neutral = unavailableCityHubTitle("Oakland", "CA");
  assert.equal(neutral, "Oakland, CA licensing inspection records");
  assert.equal(/\b0\b/.test(neutral), false);
  resetDbCooldownForTests();

  // A hub failure must not skip a profile read. A profile failure must skip the next one.
  tripDbCooldown(Date.now(), "hub");
  const duringHub = fakeClient(null, "window");
  const duringHubBundle = await readInspectionBundle(duringHub, "facility-1", "summary");
  assert.equal(duringHub.calls > 0, true);
  assert.deepEqual(duringHubBundle.degradedReasons, []);
  resetDbCooldownForTests();
  tripDbCooldown(Date.now(), "profile");
  const duringProfile = fakeClient(null, "window");
  const duringProfileBundle = await readInspectionBundle(duringProfile, "facility-1", "summary");
  assert.equal(duringProfile.calls, 0);
  assert.equal(duringProfileBundle.degradedReasons[0], "database cooldown");
  console.log("cooldown families: hub failure does not skip a profile read; profile failure does");
  resetDbCooldownForTests();

  const { LIGHT_LIST_CAP, lookupFacilityRedirect } = await import("../src/lib/facility/loadFacilityProfile");

  // `length ?? 0 >= CAP` is `length ?? false`, so any non-empty list used to query.
  // Zero rows and a single row must not. The cap must.
  async function earliestCalls(rowCount: number): Promise<{ called: boolean; date: string | null }> {
    const seen: string[] = [];
    const row = {
      id: "earliest-row",
      inspection_date: "2010-06-01",
      inspection_type: "routine",
      is_complaint: false,
      source_url: null,
      source_event_id: null,
      total_deficiency_count: 0,
      outcome: null,
      co_event_id: null,
      inspection_type_raw: null,
      survey_category: null,
      survey_subtype: null,
    };
    const rows = Array.from({ length: rowCount }, (_, index) => ({ ...row, id: `earliest-${index}` }));
    const client = {
      from(table: string) {
        const state = { table, select: "", head: false };
        const builder = {
          select(columns: string, options?: { head?: boolean }) {
            state.select = columns;
            state.head = Boolean(options?.head);
            return builder;
          },
          eq() { return builder; },
          lte() { return builder; },
          gte() { return builder; },
          lt() { return builder; },
          not() { return builder; },
          in() { return builder; },
          or() { return builder; },
          order() { return builder; },
          limit() { return builder; },
          range() { return builder; },
          then(
            resolve: (value: { data: unknown; error: null; count: number | null }) => unknown,
            reject?: (err: unknown) => unknown,
          ) {
            const name =
              state.select === "inspection_date"
                ? "earliest-inspection"
                : state.head && state.table === "inspections"
                  ? "inspection-count"
                  : state.head
                    ? "deficiency-count"
                    : state.table === "inspections" && state.select.includes("narrative_summary")
                      ? "inspection-page"
                      : state.table === "inspections"
                        ? "light-list"
                        : "deficiency-rows";
            seen.push(name);
            const result =
              name === "light-list"
                ? { data: rows, error: null, count: null }
                : name === "inspection-count"
                  ? { data: null, error: null, count: rowCount }
                  : name === "deficiency-count"
                    ? { data: null, error: null, count: 0 }
                    : name === "earliest-inspection"
                      ? { data: [{ inspection_date: "1999-01-01" }], error: null, count: null }
                      : { data: [], error: null, count: null };
            return Promise.resolve(result).then(resolve, reject);
          },
        };
        return builder;
      },
    };
    const bundle = await readInspectionBundle(client, "facility-1", "summary");
    assert.deepEqual(bundle.degradedReasons, []);
    return { called: seen.includes("earliest-inspection"), date: bundle.earliestInspectionDate };
  }

  const none = await earliestCalls(0);
  assert.equal(none.called, false);
  assert.equal(none.date, null);
  const one = await earliestCalls(1);
  assert.equal(one.called, false, "a single light-list row is under the cap");
  assert.equal(one.date, "2010-06-01");
  const capped = await earliestCalls(LIGHT_LIST_CAP);
  assert.equal(capped.called, true);
  assert.equal(capped.date, "1999-01-01");
  console.log("earliest-inspection: skipped at 0 and 1 row, called at the light-list cap");

  const robots = facilityMetadataRobots({ draft: false, degraded: true, thin: false });
  assert.deepEqual(robots, { index: false, follow: true });
  assert.equal(facilityMetadataRobots({ draft: false, degraded: false, thin: false }), undefined);
  console.log("generateFacilityMetadata degraded: robots index false");

  function slugClient(fail: boolean) {
    return {
      from() {
        const builder = {
          select() { return builder; },
          eq() { return builder; },
          in() { return builder; },
          like() { return builder; },
          limit() { return builder; },
          then(
            resolve: (value: { data: unknown; error: { message: string } | null }) => unknown,
            reject?: (err: unknown) => unknown,
          ) {
            const result = fail
              ? { data: null, error: { message: "statement timeout" } }
              : { data: [], error: null };
            return Promise.resolve(result).then(resolve, reject);
          },
        };
        return builder;
      },
    };
  }

  const missed = await lookupFacilityRedirect(slugClient(false), {
    stateCode: "CA",
    citySlug: "oakland",
    facilitySlug: "missing-home",
  });
  assert.equal(missed, "not_found");

  let slugResult: unknown = "unset";
  let slugThrew = false;
  try {
    slugResult = await lookupFacilityRedirect(slugClient(true), {
      stateCode: "CA",
      citySlug: "oakland",
      facilitySlug: "missing-home",
    });
  } catch (err) {
    slugThrew = true;
    const message = err instanceof Error ? err.message : String(err);
    assert.equal(message.includes("NEXT_HTTP_ERROR_FALLBACK"), false);
    assert.equal(message.includes("NEXT_NOT_FOUND"), false);
  }
  assert.equal(slugThrew, true);
  assert.equal(slugResult, "unset");
  console.log("slug redirect error throws, does not return not_found");
  resetDbCooldownForTests();

  // The profile and inspections pages call connection() only when
  // profileSkipsStoredPage is true. That is a failed facility or inspection
  // read. A missing snapshot with degraded=false is a normal page and is
  // stored for seven days, without the comparison block.
  const healthyProfile = {
    snapshot: { metrics: { severity: { value: 0.5, peer_median: 0.1 } } },
    degraded: false,
  };
  assert.equal(healthyProfile.degraded, false);
  assert.equal(profileSkipsStoredPage(healthyProfile), false);
  const failedProfile = {
    snapshot: healthyProfile.snapshot,
    degraded: true,
  };
  assert.equal(failedProfile.degraded, true);
  assert.equal(profileSkipsStoredPage(failedProfile), true);
  assert.equal(profileSkipsStoredPage({ snapshot: null, degraded: false }), false);
  console.log("a missing snapshot is cacheable; a failed read is not");
}

// State hub headlines must count every publishable id. PostgREST returns at
// most 1,000 rows unless the query calls .range(). A failed chunk is not a
// partial total.
{
  const { loadStateHeadlineCounts } = await import("../src/lib/data/stateHub");
  const { dbCooldownOpen: hubCooldownOpen } = await import("../src/lib/cache/failureCooldown");
  const FACILITIES = 1500;
  const PER_HOME = 6;
  const facilityIds = Array.from({ length: FACILITIES }, (_, index) => `f-${index}`);

  function headlineClient(failLaterCount: boolean) {
    let inspectionCountCalls = 0;
    return {
      from(table: string) {
        const state = {
          table,
          head: false,
          ranged: false,
          rangeFrom: 0,
          rangeTo: 0,
          ids: null as string[] | null,
        };
        const builder = {
          select(_columns: string, options?: { head?: boolean }) {
            state.head = Boolean(options?.head);
            return builder;
          },
          eq() { return builder; },
          lte() { return builder; },
          gte() { return builder; },
          in(_column: string, values: string[]) {
            state.ids = values;
            return builder;
          },
          order() { return builder; },
          range(from: number, to: number) {
            state.ranged = true;
            state.rangeFrom = from;
            state.rangeTo = to;
            return builder;
          },
          limit() { return builder; },
          maybeSingle() {
            return Promise.resolve({ data: null, error: null, count: null });
          },
          then(
            resolve: (value: { data: unknown; error: { message: string } | null; count: number | null }) => unknown,
            reject?: (err: unknown) => unknown,
          ) {
            return Promise.resolve(answer()).then(resolve, reject);
          },
        };

        function inspectionIds(ids: string[]): string[] {
          const out: string[] = [];
          for (const id of ids) {
            const n = Number(id.slice(2));
            for (let k = 0; k < PER_HOME; k += 1) out.push(`i-${n}-${k}`);
          }
          return out;
        }

        function cap<T>(rows: T[]): T[] {
          if (state.ranged) return rows.slice(state.rangeFrom, state.rangeTo + 1);
          return rows.slice(0, 1000);
        }

        function answer(): { data: unknown; error: { message: string } | null; count: number | null } {
          if (state.table === "facilities" && state.head) {
            return { data: null, error: null, count: FACILITIES };
          }
          if (state.table === "facilities") {
            return { data: cap(facilityIds).map((id) => ({ id })), error: null, count: null };
          }
          if (state.table === "inspections" && state.head) {
            const call = inspectionCountCalls;
            inspectionCountCalls += 1;
            if (failLaterCount && call > 0) {
              return { data: null, error: { message: "statement timeout" }, count: null };
            }
            return { data: null, error: null, count: (state.ids ?? []).length * PER_HOME };
          }
          if (state.table === "inspections") {
            const rows = cap(inspectionIds(state.ids ?? [])).map((id) => ({ id }));
            return { data: rows, error: null, count: null };
          }
          return { data: null, error: null, count: (state.ids ?? []).length };
        }

        return builder;
      },
    };
  }

  resetDbCooldownForTests();
  const full = await loadStateHeadlineCounts(headlineClient(false) as never, "CA", new Date("2026-12-04T12:00:00Z"));
  assert.equal(full.error, null);
  assert.equal(full.facilityIds.length, FACILITIES);
  assert.equal(full.inspections, FACILITIES * PER_HOME);
  assert.equal(full.severeCitations, FACILITIES * PER_HOME);
  assert.equal(hubCooldownOpen(Date.now(), "hub"), false);
  console.log("state headline counts include every facility id past the 1000-row cap");

  resetDbCooldownForTests();
  const failed = await loadStateHeadlineCounts(headlineClient(true) as never, "CA", new Date("2026-12-04T12:00:00Z"));
  assert.equal(failed.error, "statement timeout");
  assert.equal(failed.inspections, 0);
  assert.equal(failed.severeCitations, 0);
  assert.notEqual(failed.inspections, 200 * PER_HOME);
  console.log("state headline failed chunk: degraded, not a partial total");
  resetDbCooldownForTests();
}

// Inspections and severe deficiencies share one date window. A visit before
// the cutoff is in neither total, and both inspection queries use the same bounds.
{
  const { loadStateHeadlineCounts, headlineLookbackWindow } = await import("../src/lib/data/stateHub");
  const now = new Date("2026-12-04T12:00:00Z");
  const window = headlineLookbackWindow(now);
  const visits = [
    { id: "in-1a", facilityId: "f1", date: window.today },
    { id: "in-1b", facilityId: "f1", date: window.cutoff },
    { id: "out-1a", facilityId: "f1", date: "2020-01-01" },
    { id: "out-1b", facilityId: "f1", date: "2020-06-01" },
    { id: "out-1c", facilityId: "f1", date: "2024-12-03" },
    { id: "in-2a", facilityId: "f2", date: window.today },
    { id: "in-2b", facilityId: "f2", date: window.cutoff },
    { id: "out-2a", facilityId: "f2", date: "2019-01-01" },
    { id: "out-2b", facilityId: "f2", date: "2019-06-01" },
    { id: "out-2c", facilityId: "f2", date: "2024-01-01" },
  ];
  const dateBounds: Array<{ gte: string | null; lte: string | null; head: boolean }> = [];

  function windowClient() {
    return {
      from(table: string) {
        const state = {
          table,
          head: false,
          ranged: false,
          rangeFrom: 0,
          rangeTo: 0,
          ids: null as string[] | null,
          gte: null as string | null,
          lte: null as string | null,
        };
        const builder = {
          select(_columns: string, options?: { head?: boolean }) {
            state.head = Boolean(options?.head);
            return builder;
          },
          eq() { return builder; },
          gte(column: string, value: string) {
            if (column === "inspection_date") state.gte = value;
            return builder;
          },
          lte(column: string, value: string) {
            if (column === "inspection_date") state.lte = value;
            return builder;
          },
          in(_column: string, values: string[]) {
            state.ids = values;
            return builder;
          },
          order() { return builder; },
          range(from: number, to: number) {
            state.ranged = true;
            state.rangeFrom = from;
            state.rangeTo = to;
            return builder;
          },
          then(
            resolve: (value: { data: unknown; error: null; count: number | null }) => unknown,
            reject?: (err: unknown) => unknown,
          ) {
            return Promise.resolve(answer()).then(resolve, reject);
          },
        };

        function matchedVisits() {
          return visits.filter((visit) => {
            if (state.ids && !state.ids.includes(visit.facilityId)) return false;
            if (state.gte && visit.date < state.gte) return false;
            if (state.lte && visit.date > state.lte) return false;
            return true;
          });
        }

        function answer(): { data: unknown; error: null; count: number | null } {
          if (state.table === "facilities" && state.head) {
            return { data: null, error: null, count: 2 };
          }
          if (state.table === "facilities") {
            return { data: [{ id: "f1" }, { id: "f2" }], error: null, count: null };
          }
          if (state.table === "inspections") {
            dateBounds.push({ gte: state.gte, lte: state.lte, head: state.head });
            const matched = matchedVisits();
            if (state.head) return { data: null, error: null, count: matched.length };
            const rows = matched.map((visit) => ({ id: visit.id }));
            const page = state.ranged ? rows.slice(state.rangeFrom, state.rangeTo + 1) : rows.slice(0, 1000);
            return { data: page, error: null, count: null };
          }
          return { data: null, error: null, count: (state.ids ?? []).length };
        }

        return builder;
      },
    };
  }

  resetDbCooldownForTests();
  const counted = await loadStateHeadlineCounts(windowClient() as never, "CA", now);
  assert.equal(counted.error, null);
  assert.equal(counted.inspections, 4);
  assert.equal(counted.severeCitations, 4);
  const heads = dateBounds.filter((bound) => bound.head);
  const lists = dateBounds.filter((bound) => !bound.head);
  assert.equal(heads.length > 0, true);
  assert.equal(lists.length > 0, true);
  for (const bound of dateBounds) {
    assert.equal(bound.gte, window.cutoff);
    assert.equal(bound.lte, window.today);
  }
  assert.equal(heads[0]?.gte, lists[0]?.gte);
  assert.equal(heads[0]?.lte, lists[0]?.lte);
  console.log("state headline inspections and severe counts share one 24-month window");
  resetDbCooldownForTests();
}

{
  const { loadPreviousLicensesAtAddress } = await import("../src/lib/facility/previousLicense");
  const { loadFacilityCosts } = await import("../src/lib/cost/loadFacilityCosts");
  const { browseCitationCountsUnavailable, stateFacilitiesRobots } = await import(
    "../src/lib/facility/recordAvailability"
  );
  const { listAbsenceLabel } = await import("../src/lib/facility/pageCopy");

  function licenseClient(message: string | null) {
    const builder = {
      select() { return builder; },
      eq() { return builder; },
      like() { return builder; },
      neq() { return builder; },
      limit() { return builder; },
      then(
        resolve: (value: { data: unknown; error: { message: string } | null }) => unknown,
        reject?: (err: unknown) => unknown,
      ) {
        const result = message
          ? { data: null, error: { message } }
          : { data: [], error: null };
        return Promise.resolve(result).then(resolve, reject);
      },
    };
    return { from() { return builder; } };
  }

  resetDbCooldownForTests();
  const previous = await loadPreviousLicensesAtAddress(
    {
      id: "home-1",
      stateCode: "CA",
      street: "1 Main St",
      zip: "94611",
      stateSlug: "california",
    },
    licenseClient("statement timeout") as never,
  );
  assert.deepEqual(previous.licenses, []);
  assert.equal(previous.degradedReason?.startsWith("previous-license"), true);
  assert.equal(dbCooldownOpen(Date.now(), "profile"), true);
  assert.equal(dbCooldownOpen(Date.now(), "hub"), false);
  console.log("previous-license error: profile degraded, section is not an empty none");

  resetDbCooldownForTests();
  const costs = await loadFacilityCosts(
    ["home-1"],
    { rpc: async () => ({ data: null, error: { message: "statement timeout" } }) } as never,
  );
  assert.deepEqual(costs.rows, []);
  assert.equal(costs.degradedReason?.startsWith("facility-costs"), true);
  const { cityMemoryCareBand } = await import("../src/lib/cost/costBand");
  assert.equal(cityMemoryCareBand(costs), null);
  assert.equal(dbCooldownOpen(Date.now(), "profile"), true);
  assert.equal(dbCooldownOpen(Date.now(), "hub"), false);
  console.log("facility-costs error: profile degraded, section is not an empty none");
  resetDbCooldownForTests();

  const absence = listAbsenceLabel("CA");
  assert.equal(absence, "No citations on file (all years)");
  assert.equal(browseCitationCountsUnavailable(true, false), true);
  assert.equal(browseCitationCountsUnavailable(true, true), false);
  assert.deepEqual(stateFacilitiesRobots(true), { index: false, follow: true });
  assert.equal(stateFacilitiesRobots(false), undefined);
  console.log("degraded browse: citation chips hidden, state list noindex");
}

console.log("test_snapshot_cache: ok");
}

void main();
