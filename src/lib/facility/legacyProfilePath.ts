import type { SupabaseClient } from "@supabase/supabase-js";
import { canonicalCitySlug } from "@/lib/redirects/saintCityAliases";
import { stateFromSlug } from "@/lib/states";

/**
 * Profiles used to live at /{state}/{facility-slug}, before the city level.
 * Google still requests about 123 of those (Search Console "Not found (404)",
 * 2026-12-13: 91 Pennsylvania, 25 California). Each slug is unchanged on the
 * current profile, so the hub route sends a matching published slug to
 * /{state}/{city}/{slug} with a permanent redirect.
 *
 * Returns null for anything else (unknown slug, unpublished home, more than
 * one match, or a read error), so the route keeps its 404.
 */
export async function legacyProfilePath(
  supabase: SupabaseClient | null,
  stateSlug: string,
  slug: string,
): Promise<string | null> {
  const state = stateFromSlug(stateSlug);
  if (!supabase || !state || !/^[a-z0-9-]+$/.test(slug)) return null;
  const { data, error } = await supabase
    .from("facilities")
    .select("city_slug, slug")
    .eq("state_code", state.code)
    .eq("slug", slug)
    .eq("publishable", true)
    .limit(2);
  if (error || !data || data.length !== 1) return null;
  const row = data[0] as { city_slug: string | null; slug: string };
  if (!row.city_slug) return null;
  return `/${state.slug}/${canonicalCitySlug(state.code, row.city_slug)}/${row.slug}`;
}
