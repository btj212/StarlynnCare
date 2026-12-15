import { cache } from "react";
import { tryPublicSupabaseClient } from "@/lib/supabase/server";

export type StateMemoryCareCounts = {
  /** Published homes in the state. */
  listed: number;
  /** Published homes whose record serves memory care. */
  memoryCare: number;
};

/**
 * Published and labeled home counts for one state. Null when either count
 * fails: a failed read must never render as zero, so callers show no number
 * and no link instead.
 */
export const loadStateMemoryCareCounts = cache(async function loadStateMemoryCareCounts(
  stateCode: string,
): Promise<StateMemoryCareCounts | null> {
  const supabase = tryPublicSupabaseClient();
  if (!supabase) return null;
  const code = stateCode.toUpperCase();
  const [listed, memoryCare] = await Promise.all([
    supabase
      .from("facilities")
      .select("id", { count: "exact", head: true })
      .eq("state_code", code)
      .eq("publishable", true),
    supabase
      .from("facilities")
      .select("id", { count: "exact", head: true })
      .eq("state_code", code)
      .eq("publishable", true)
      .eq("serves_memory_care", true),
  ]);
  if (listed.error || memoryCare.error || listed.count == null || memoryCare.count == null) {
    console.error(
      `[memoryCareList] ${code} counts failed:`,
      listed.error?.message ?? memoryCare.error?.message ?? "no count returned",
    );
    return null;
  }
  return { listed: listed.count, memoryCare: memoryCare.count };
});

/**
 * Whether a state hub may call itself a memory care hub: only when every
 * published home there is labeled. Today that is Illinois and Texas. A failed
 * count says no.
 */
export function stateHubIsAllMemoryCare(counts: StateMemoryCareCounts | null): boolean {
  return counts != null && counts.listed > 0 && counts.memoryCare === counts.listed;
}
