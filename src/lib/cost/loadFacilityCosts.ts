import { cooldownOpenNow, tripDbCooldown } from "@/lib/cache/failureCooldown";
import { tryPublicSupabaseClient } from "@/lib/supabase/server";
import type { CostRow } from "@/lib/cost/costBand";

type PublicDb = NonNullable<ReturnType<typeof tryPublicSupabaseClient>>;

export type FacilityCostLoad = {
  rows: CostRow[];
  /** Set when the read failed. Empty rows are not "no price on file". */
  degradedReason: string | null;
};

/**
 * Listed prices for homes, from `facility_costs` (migration 0074).
 * A failed read sets the profile cooldown and a reason. It does not
 * look like a home with no listed price.
 */
export async function loadFacilityCosts(
  facilityIds: string[],
  db?: PublicDb | null,
): Promise<FacilityCostLoad> {
  if (facilityIds.length === 0) return { rows: [], degradedReason: null };
  if (cooldownOpenNow("profile")) {
    return { rows: [], degradedReason: "facility-costs: database cooldown" };
  }
  const supabase = db === undefined ? tryPublicSupabaseClient() : db;
  if (!supabase) return { rows: [], degradedReason: null };
  const { data, error } = await supabase.rpc("facility_costs", { p_facility_ids: facilityIds });
  if (error) {
    console.error("[facility-costs]", error.message);
    tripDbCooldown(Date.now(), "profile");
    return { rows: [], degradedReason: `facility-costs: ${error.message}` };
  }
  return { rows: (data ?? []) as CostRow[], degradedReason: null };
}
