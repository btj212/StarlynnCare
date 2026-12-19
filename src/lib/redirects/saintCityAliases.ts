/**
 * Explicit saint-* → st-* city-slug aliases.
 *
 * Only the pairs below are rewritten. Single-form cities such as
 * oregon/saint-helens, utah/saint-george, and missouri/saint-james stay
 * as stored. Lookups accept either a state slug ("missouri") or a
 * 2-letter code ("MO"), case-insensitive.
 *
 * citySlugGroup lets hub and profile queries match saint-* rows before
 * the companion facilities.city_slug cleanup lands, so canonical st-*
 * URLs stay HTTP 200 with zero 404s in both states.
 */

export type SaintCityAlias = {
  stateSlug: string;
  stateCode: string;
  fromCitySlug: string;
  toCitySlug: string;
};

export const SAINT_CITY_ALIASES: readonly SaintCityAlias[] = [
  { stateSlug: "minnesota", stateCode: "MN", fromCitySlug: "saint-anthony", toCitySlug: "st-anthony" },
  { stateSlug: "minnesota", stateCode: "MN", fromCitySlug: "saint-paul", toCitySlug: "st-paul" },
  { stateSlug: "missouri", stateCode: "MO", fromCitySlug: "saint-charles", toCitySlug: "st-charles" },
  { stateSlug: "missouri", stateCode: "MO", fromCitySlug: "saint-louis", toCitySlug: "st-louis" },
  { stateSlug: "pennsylvania", stateCode: "PA", fromCitySlug: "saint-marys", toCitySlug: "st-marys" },
  { stateSlug: "pennsylvania", stateCode: "PA", fromCitySlug: "upper-saint-clair", toCitySlug: "upper-st-clair" },
];

function normalizeToken(value: string): string {
  return value.trim().toLowerCase();
}

function aliasForState(stateSlugOrCode: string): SaintCityAlias[] {
  const key = normalizeToken(stateSlugOrCode);
  if (!key) return [];
  return SAINT_CITY_ALIASES.filter(
    (row) => row.stateSlug === key || row.stateCode.toLowerCase() === key,
  );
}

function pairForCity(stateSlugOrCode: string, citySlug: string): SaintCityAlias | null {
  const city = normalizeToken(citySlug);
  if (!city) return null;
  return (
    aliasForState(stateSlugOrCode).find(
      (row) => row.fromCitySlug === city || row.toCitySlug === city,
    ) ?? null
  );
}

/** Canonical st-* slug when (state, citySlug) is a listed alias; otherwise citySlug unchanged. */
export function canonicalCitySlug(stateSlugOrCode: string, citySlug: string): string {
  const pair = pairForCity(stateSlugOrCode, citySlug);
  if (!pair) return citySlug;
  return pair.toCitySlug;
}

/**
 * `[canonical, ...aliases]` for a listed pair (deduped). Unlisted cities
 * return `[citySlug]` so callers can always pass the result to `.in()`.
 */
export function citySlugGroup(stateSlugOrCode: string, citySlug: string): string[] {
  const pair = pairForCity(stateSlugOrCode, citySlug);
  if (!pair) return [citySlug];
  return pair.fromCitySlug === pair.toCitySlug
    ? [pair.toCitySlug]
    : [pair.toCitySlug, pair.fromCitySlug];
}

/** Expand a region's city_slug list so saint-* rows still match the canonical hub. */
export function expandCitySlugs(
  stateSlugOrCode: string,
  slugs: readonly string[],
): string[] {
  const out: string[] = [];
  const seen = new Set<string>();
  for (const slug of slugs) {
    for (const item of citySlugGroup(stateSlugOrCode, slug)) {
      const key = normalizeToken(item);
      if (!key || seen.has(key)) continue;
      seen.add(key);
      out.push(item);
    }
  }
  return out;
}

/** True when two city slugs name the same listed saint/st pair, or are equal. */
export function citySlugsMatch(
  stateSlugOrCode: string,
  left: string,
  right: string,
): boolean {
  return canonicalCitySlug(stateSlugOrCode, left) === canonicalCitySlug(stateSlugOrCode, right);
}

export type SaintCityRedirect = {
  source: string;
  destination: string;
  permanent: true;
};

/**
 * 308s for each alias. `/facilities` points at the canonical hub so the
 * unfiltered browse URL does not chain through `/{st-*}/facilities`.
 */
export function saintCityAliasRedirects(): SaintCityRedirect[] {
  const rules: SaintCityRedirect[] = [];
  for (const row of SAINT_CITY_ALIASES) {
    const prefixes = [row.stateSlug, row.stateCode.toLowerCase()];
    for (const prefix of prefixes) {
      rules.push(
        {
          source: `/${prefix}/${row.fromCitySlug}`,
          destination: `/${row.stateSlug}/${row.toCitySlug}`,
          permanent: true,
        },
        {
          source: `/${prefix}/${row.fromCitySlug}/facilities`,
          destination: `/${row.stateSlug}/${row.toCitySlug}`,
          permanent: true,
        },
        {
          source: `/${prefix}/${row.fromCitySlug}/:path*`,
          destination: `/${row.stateSlug}/${row.toCitySlug}/:path*`,
          permanent: true,
        },
      );
    }
  }
  return rules;
}
