import { ONLINE_STATES } from "@/lib/states/online";
import { canonicalCitySlug } from "@/lib/redirects/saintCityAliases";
import { COVERED_STATES, isHiddenState, stateFromCode } from "@/lib/states";

export function normalizeZip(raw: string): string | null {
  const digits = raw.replace(/\D/g, "");
  if (digits.length < 5) return null;
  return digits.slice(0, 5);
}

/**
 * First-three-digit ranges for states we cover. Used only when no facility
 * row has that ZIP, so the "not covered" link can name the state.
 */
const ZIP3_RANGES: Array<{ from: number; to: number; code: string }> = [
  { from: 150, to: 196, code: "PA" },
  { from: 550, to: 567, code: "MN" },
  { from: 600, to: 629, code: "IL" },
  { from: 630, to: 658, code: "MO" },
  { from: 800, to: 816, code: "CO" },
  { from: 840, to: 847, code: "UT" },
  { from: 850, to: 865, code: "AZ" },
  { from: 900, to: 961, code: "CA" },
  { from: 970, to: 979, code: "OR" },
  { from: 980, to: 994, code: "WA" },
  { from: 733, to: 733, code: "TX" },
  { from: 750, to: 799, code: "TX" },
  { from: 885, to: 885, code: "TX" },
  ...Object.values(ONLINE_STATES).flatMap((state) => state.zip3.map(([from, to]) => ({ from, to, code: state.code }))),
];

export function zipPrefixToState(zip: string): string | null {
  const n = Number(zip.slice(0, 3));
  if (!Number.isFinite(n)) return null;
  const hit = ZIP3_RANGES.find((range) => n >= range.from && n <= range.to);
  if (!hit || isHiddenState(hit.code)) return null;
  return COVERED_STATES.some((state) => state.code === hit.code) ? hit.code : null;
}

export type ZipHubRow = {
  city_slug: string | null;
  state_code: string | null;
};

export function pickCityHub(rows: ZipHubRow[]): { stateCode: string; citySlug: string } | null {
  const counts = new Map<string, { stateCode: string; citySlug: string; n: number }>();
  for (const row of rows) {
    const stateCode = row.state_code?.trim().toUpperCase() ?? "";
    const rawSlug = row.city_slug?.trim() ?? "";
    const citySlug = rawSlug ? canonicalCitySlug(stateCode, rawSlug) : "";
    if (!stateCode || !citySlug || isHiddenState(stateCode)) continue;
    const key = `${stateCode}:${citySlug}`;
    const cur = counts.get(key);
    if (cur) cur.n += 1;
    else counts.set(key, { stateCode, citySlug, n: 1 });
  }
  let best: { stateCode: string; citySlug: string; n: number } | null = null;
  for (const value of counts.values()) {
    if (!best || value.n > best.n) best = value;
  }
  return best ? { stateCode: best.stateCode, citySlug: best.citySlug } : null;
}

export type ZipLookupResult =
  | { covered: true; path: string; stateName: string; stateSlug: string }
  | { covered: false; path: null; stateName: string | null; stateSlug: string | null };

export function zipLookupResult(input: {
  hub: { stateCode: string; citySlug: string } | null;
  fallbackStateCode: string | null;
}): ZipLookupResult {
  if (input.hub) {
    const state = stateFromCode(input.hub.stateCode);
    if (state) {
      return {
        covered: true,
        path: `/${state.slug}/${input.hub.citySlug}`,
        stateName: state.name,
        stateSlug: state.slug,
      };
    }
  }
  const fallback = input.fallbackStateCode ? stateFromCode(input.fallbackStateCode) : null;
  return {
    covered: false,
    path: null,
    stateName: fallback?.name ?? null,
    stateSlug: fallback?.slug ?? null,
  };
}
