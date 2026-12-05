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

async function readSnapshotFromDatabase(facilityId: string): Promise<SnapshotPayload> {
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
  if (stored?.snapshot != null) {
    return stored.snapshot as SnapshotPayload;
  }
  const { data, error } = await supabase.rpc("facility_snapshot", {
    p_facility_id: facilityId,
  });
  if (error) throw new Error(error.message);
  if (data == null) throw new Error("facility_snapshot returned no data");
  return data as SnapshotPayload;
}

/**
 * Next data cache for one facility. The id is part of the key and the tag.
 * The inner function throws on a null or failed RPC so Next does not store
 * that result. A throw leaves any previous entry in place.
 *
 * The family cooldown is checked inside this callback so a data-cache hit
 * still serves during a burst. Only a cache miss is skipped.
 *
 * Do not edit the arrow function passed to unstable_cache. Next 16.2.6
 * keys the data cache from cb.toString(). Any edit empties every cached
 * snapshot on the next deploy. Put changes in readSnapshotFromDatabase.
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
        clearDbCooldown("profile");
        return data;
      } catch (err) {
        tripDbCooldown(now, "profile");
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
 * Last good snapshot for this server instance, with Next's data cache in
 * front of the RPC. A missing client returns null without logging: local
 * dev without Supabase is not an RPC failure. A failed read logs
 * `served_stale=true` when an older value was returned.
 */
export async function fetchFacilitySnapshot(
  facilityId: string,
): Promise<SnapshotPayload | null> {
  if (!tryPublicSupabaseClient()) return null;

  const now = Date.now();
  const result = await readWithStaleOnError({
    key: facilityId,
    ttlMs: SNAPSHOT_TTL_SECONDS * 1000,
    now,
    store: memory,
    load: () => readSnapshotFromNextCache(facilityId),
  });

  if (result.errorMessage) {
    console.error(
      `[loadFacilityProfile] snapshot RPC error: ${result.errorMessage} served_stale=${result.servedStale}`,
    );
  }
  return result.value;
}
