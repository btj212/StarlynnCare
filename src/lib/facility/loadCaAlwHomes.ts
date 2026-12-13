import type { SupabaseClient } from "@supabase/supabase-js";
import { facilityDisplayName } from "@/lib/facility/aliases";
import { parentCountyForCity, regionFromSlug } from "@/lib/regions";

/**
 * Published California homes on DHCS's Assisted Living Waiver list, grouped
 * by the county hub they belong to, for the Medi-Cal page.
 *
 * Only `publishable` homes with `ca_alw_listed_as_of` set are read. That
 * column is set only for an address-and-name or name-and-city match
 * (scrapers/ca_alw_ingest.py), so ambiguous and name-mismatch DHCS rows
 * never appear here.
 *
 * Grouping uses the county regions in `src/lib/regions.ts`, so a group's
 * count matches what that county hub shows. A city with no county region
 * keeps its own city hub name (San Francisco) or falls under "Other
 * California cities"; we never guess a county.
 */

export type CaAlwHome = {
  id: string;
  name: string;
  city: string | null;
  slug: string;
  city_slug: string;
  ca_alw_listed_as_of: string;
  marketing_name?: string | null;
  content_marketing_name?: string | null;
};

/** The name the profile shows: sourced marketing name, else the formatted license name. */
export function caAlwHomeDisplayName(home: CaAlwHome): string {
  return facilityDisplayName({
    name: home.name,
    marketing_name: home.marketing_name,
    content: { marketing_name: home.content_marketing_name ?? null },
  });
}

export type CaAlwGroup = {
  name: string;
  /** County or city hub path when one exists. */
  hubHref: string | null;
  homes: CaAlwHome[];
};

export type CaAlwHomesResult = {
  total: number;
  listedAsOf: string | null;
  groups: CaAlwGroup[];
};

export const CA_ALW_OTHER_GROUP = "Other California cities";

export async function loadCaAlwHomes(supabase: SupabaseClient): Promise<CaAlwHomesResult | null> {
  const pageSize = 1000;
  const homes: CaAlwHome[] = [];
  for (let from = 0; ; from += pageSize) {
    const { data, error } = await supabase
      .from("facilities")
      .select("id, name, city, slug, city_slug, ca_alw_listed_as_of, marketing_name, content_marketing_name:content->>marketing_name")
      .eq("state_code", "CA")
      .eq("publishable", true)
      .not("ca_alw_listed_as_of", "is", null)
      .order("id")
      .range(from, from + pageSize - 1);
    if (error) {
      console.error("[loadCaAlwHomes]", error.message);
      return null;
    }
    const page = (data ?? []) as CaAlwHome[];
    homes.push(...page);
    if (page.length < pageSize) break;
  }
  return groupCaAlwHomes(homes);
}

export function groupCaAlwHomes(homes: readonly CaAlwHome[]): CaAlwHomesResult {
  const groups = new Map<string, CaAlwGroup>();
  for (const home of homes) {
    const county = parentCountyForCity("CA", home.city_slug);
    const city = county ? null : regionFromSlug("california", home.city_slug);
    const region = county ?? city;
    const name = region ? region.name : CA_ALW_OTHER_GROUP;
    const group = groups.get(name) ?? {
      name,
      hubHref: region ? `/california/${region.slug}` : null,
      homes: [],
    };
    group.homes.push(home);
    groups.set(name, group);
  }
  for (const group of groups.values()) {
    group.homes.sort((a, b) => caAlwHomeDisplayName(a).localeCompare(caAlwHomeDisplayName(b)));
  }
  const sorted = [...groups.values()].sort((a, b) => {
    if (a.name === CA_ALW_OTHER_GROUP) return 1;
    if (b.name === CA_ALW_OTHER_GROUP) return -1;
    return a.name.localeCompare(b.name);
  });
  const listedAsOf = homes.map((h) => h.ca_alw_listed_as_of).sort().at(-1) ?? null;
  return { total: homes.length, listedAsOf, groups: sorted };
}
