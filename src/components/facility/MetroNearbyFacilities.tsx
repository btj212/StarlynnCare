import Link from "next/link";
import { tryPublicSupabaseClient } from "@/lib/supabase/server";
import { countyRegionContainingCitySlug } from "@/lib/regionsCountyLookup";
import { stateFromSlug } from "@/lib/states";
import { formatFacilityName } from "@/lib/facility/displayName";
import { careSettingCopy } from "@/lib/city-hub/careSetting";

type Props = {
  facilityId: string;
  citySlug: string;
  stateSlug: string;
  /** When false, the deck does not call the nearby homes memory care. */
  memoryCare?: boolean;
};

type Row = {
  id: string;
  name: string;
  city: string | null;
  slug: string;
  city_slug: string;
};

const MAX_NEARBY = 8;

/**
 * The nearest homes in other cities within the same county region (cross-metro discovery).
 * Only homes that are in the sitemap are listed.
 */
export async function MetroNearbyFacilities({
  facilityId,
  citySlug,
  stateSlug,
  memoryCare = true,
}: Props) {
  const stateInfo = stateFromSlug(stateSlug);
  if (!stateInfo) return null;

  const county = countyRegionContainingCitySlug(stateInfo.code, citySlug);
  const siblingSlugs =
    county?.citySlugs.filter((s) => s.toLowerCase() !== citySlug.toLowerCase()) ?? [];
  if (siblingSlugs.length === 0) return null;

  const supabase = tryPublicSupabaseClient();
  if (!supabase) return null;

  const { data: raw, error } = await supabase.rpc("related_facilities", {
    p_facility_id: facilityId,
    p_city_slugs: siblingSlugs,
    p_limit: MAX_NEARBY,
  });
  if (error) {
    console.error("[metro-nearby] related_facilities failed:", error.message);
    return null;
  }
  if (!raw?.length) return null;

  const ranked = raw as Row[];
  const setting = careSettingCopy(stateInfo.code);
  const nearbyNoun = memoryCare ? (setting.memoryCareNoun ?? setting.hubNoun) : "licensed care homes";

  return (
    <section className="border-t border-paper-rule pt-12 mt-12">
      <div className="mb-3 font-[family-name:var(--font-sans)] text-[13px] font-semibold uppercase tracking-[0.14em] text-teal inline-block">
        Nearby cities · same county
      </div>
      <h2 className="font-[family-name:var(--font-sans)] font-semibold text-[28px] leading-[1.1] tracking-[-0.01em] text-ink mb-3">
        More options <em>in neighboring cities</em>
      </h2>
      <p className="text-[14px] text-ink-3 max-w-[72ch] leading-relaxed mb-8">
        {nearbyNoun.charAt(0).toUpperCase()}
        {nearbyNoun.slice(1)} in other cities within this county region — useful when your
        search radius crosses city limits.
      </p>

      <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-4">
        {ranked.map((f) => (
          <Link
            key={f.id}
            href={`/${stateSlug}/${f.city_slug}/${f.slug}`}
            className="card-lift flex min-h-[5rem] flex-col gap-1 rounded-2xl border border-clearing-rule-2 bg-clearing-card px-5 py-4 text-ink no-underline shadow-[var(--shadow-card)] transition-colors hover:border-teal/25"
          >
            <span className="font-[family-name:var(--font-sans)] font-semibold text-[17px] leading-[1.15] tracking-[-0.005em]">
              {formatFacilityName(f.name)}
            </span>
            {f.city && (
              <span className="font-[family-name:var(--font-mono)] text-[11px] text-ink-3 tracking-[0.06em]">
                {f.city}
              </span>
            )}
          </Link>
        ))}
      </div>
    </section>
  );
}
