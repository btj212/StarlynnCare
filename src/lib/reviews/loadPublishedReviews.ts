import { cooldownOpenNow, tripDbCooldown } from "@/lib/cache/failureCooldown";
import { tryPublicSupabaseClient } from "@/lib/supabase/server";
import type { Review } from "@/components/reviews/ReviewCard";

export type PublishedReviewsLoad = {
  reviews: Review[];
  /** True when the read failed or was skipped. An empty list is not "no reviews". */
  degraded: boolean;
  reason: string | null;
};

export async function loadPublishedReviews(facilityId: string): Promise<PublishedReviewsLoad> {
  const supabase = tryPublicSupabaseClient();
  if (!supabase) return { reviews: [], degraded: false, reason: null };
  if (cooldownOpenNow("profile")) {
    return { reviews: [], degraded: true, reason: "reviews: database cooldown" };
  }
  const { data, error } = await supabase
    .from("reviews")
    .select("*")
    .eq("facility_id", facilityId)
    .eq("status", "published")
    .order("created_at", { ascending: false });
  if (error) {
    console.error(`[loadPublishedReviews] ${error.message}`);
    tripDbCooldown(Date.now(), "profile");
    return { reviews: [], degraded: true, reason: `reviews: ${error.message}` };
  }
  return { reviews: (data ?? []) as Review[], degraded: false, reason: null };
}
