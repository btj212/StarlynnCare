import { unstable_cache } from "next/cache";
import {
  clearDbCooldown,
  dbCooldownOpen,
  tripDbCooldown,
} from "@/lib/cache/failureCooldown";
import { LruMap } from "@/lib/cache/lruMap";
import { readWithStaleOnError, type CacheEntry } from "@/lib/cache/staleOnError";
import type { SnapshotPayload } from "@/lib/facility/loadFacilityProfile";
import { tryPublicSupabaseClient } from "@/lib/supabase/server";

/** 24 hours. Matches the Next data-cache `revalidate` below. */
export const SNAPSHOT_TTL_SECONDS = 86_400;

/**
 * Per-instance last-good map. One warm instance can see thousands of
 * facility ids; past this cap the oldest entry is dropped.
 */
export const SNAPSHOT_MEMORY_CAP = 2_000;

const memory = new LruMap<string, CacheEntry<SnapshotPayload>>(SNAPSHOT_MEMORY_CAP);

/** Thrown when the store has no row. Not a database failure, and not cached. */
export const SNAPSHOT_NOT_STORED = "snapshot not stored";

async function readSnapshotFromDatabase(
  facilityId: string,
): Promise<SnapshotPayload | null> {
  const supabase = tryPublicSupabaseClient();
  if (!supabase) {
    throw new Error("Supabase is not configured.");
  }
  const { data: stored, error: storeError } = await supabase
    .from("facility_snapshot_store")
    .select("snapshot")
    .eq("facility_id", facilityId)
    .maybeSingle();
  if (storeError) throw new Error(storeError.message);
  if (stored?.snapshot == null) return null;
  return stored.snapshot as SnapshotPayload;
}

/**
 * Next data cache for one facility. The id is part of the key and the tag.
 * A missing row throws so Next does not store the miss. A real read error
 * throws too, and opens the profile cooldown. A missing row does not.
 *
 * The family cooldown is checked inside this callback so a data-cache hit
 * still serves during a burst. Only a cache miss is skipped.
 *
 * Next 16.2.6 keys this cache from the arrow's source text. This arrow was
 * edited once, on purpose, when the live RPC left the request path. Do not
 * edit it again for a drive-by change.
 */
function readSnapshotFromNextCache(facilityId: string): Promise<SnapshotPayload> {
  return unstable_cache(
    async () => {
      const now = Date.now();
      if (dbCooldownOpen(now, "profile")) {
        throw new Error("database cooldown");
      }
      try {
        const data = await readSnapshotFromDatabase(facilityId);
        if (data == null) throw new Error(SNAPSHOT_NOT_STORED);
        clearDbCooldown("profile");
        return data;
      } catch (err) {
        const message = err instanceof Error ? err.message : "";
        if (message !== SNAPSHOT_NOT_STORED) tripDbCooldown(now, "profile");
        throw err;
      }
    },
    ["facility-snapshot", facilityId],
    {
      revalidate: SNAPSHOT_TTL_SECONDS,
      tags: [`facility-snapshot:${facilityId}`, "facility-snapshot"],
    },
  )();
}

/**
 * Last good snapshot for this server instance, then the stored row.
 * A missing row returns null and is not logged: the page renders without
 * the comparison block. A missing client returns null without logging.
 * A real read error with nothing cached throws, so the page is not stored.
 * A real read error with a last-good value returns that value and logs
 * `served_stale=true`.
 */
export async function fetchFacilitySnapshot(
  facilityId: string,
): Promise<SnapshotPayload | null> {
  if (!tryPublicSupabaseClient()) return null;

  const now = Date.now();
  const result = await readWithStaleOnError({
    key: facilityId,
    // A fresh memory hit would skip the data cache. revalidateTag must be
    // able to show a newly stored snapshot on the next render, or the
    // seven-day page is baked from the old comparison. Memory is only the
    // last-good value when the read fails.
    ttlMs: 0,
    now,
    store: memory,
    load: () => readSnapshotFromNextCache(facilityId),
  });

  if (result.errorMessage === SNAPSHOT_NOT_STORED) return null;
  if (result.errorMessage) {
    console.error(
      `[loadFacilityProfile] snapshot read error: ${result.errorMessage} served_stale=${result.servedStale}`,
    );
    if (result.value == null) throw new Error(result.errorMessage);
  }
  return result.value;
}
