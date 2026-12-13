/**
 * California Assisted Living Waiver (ALW) participation.
 *
 * `facilities.ca_alw_listed_as_of` is set by scrapers/ca_alw_ingest.py when
 * DHCS's participating-facility list matches the home (migration 0093). The
 * date is the DHCS list's last edit. A home not on the list, or not matched,
 * has null, and the page says nothing either way: an unmatched home may
 * still participate, so absence is never shown as "no".
 */

export const CA_ALW_SOURCE_URL =
  "https://www.dhcs.ca.gov/services/long-term-care-alternatives-home-and-community-based-service-options/assisted-living-waiver-program-participating-facilities/";

export const CA_ALW_BADGE_LABEL = "Medi-Cal Assisted Living Waiver";

/** The Medi-Cal page section that lists every matched waiver home, by county. */
export const CA_ALW_LIST_HREF = "/library/medi-cal-and-memory-care#waiver-homes";

/**
 * What the waiver pays and how scarce openings are. Every place that names a
 * waiver home says this, so a family does not read "on the list" as "Medi-Cal
 * covers the whole bill" or "a bed is waiting".
 */
export const CA_ALW_PAYS_NOTE =
  "The waiver pays for care services, not room and board, and waiver openings are limited, so confirm with the home.";

/** Hubs show at most this many waiver homes and link to the full list. */
export const CA_ALW_HUB_LIMIT = 10;

/** "March 3, 2026" from "2026-03-03"; null for a missing or bad date. */
export function caAlwListedOn(value: string | null | undefined): string | null {
  if (!value) return null;
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(value);
  if (!match) return null;
  const date = new Date(Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3])));
  if (Number.isNaN(date.getTime())) return null;
  return date.toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric", timeZone: "UTC" });
}

/** True only for a California home DHCS lists as an ALW facility. */
export function caAlwListed(stateCode: string, listedAsOf: string | null | undefined): boolean {
  return stateCode.toUpperCase() === "CA" && caAlwListedOn(listedAsOf) !== null;
}

/** Screen-reader and title text for the badge, naming the source and date. */
export function caAlwBadgeTitle(listedAsOf: string | null | undefined): string {
  const on = caAlwListedOn(listedAsOf);
  return on
    ? `DHCS lists this home as an Assisted Living Waiver facility (list dated ${on}). Opens the DHCS list.`
    : "Opens the DHCS Assisted Living Waiver list.";
}

/** FAQ answer for a listed home; null otherwise. */
export function caAlwFaqPair(input: {
  name: string;
  stateCode: string;
  listedAsOf?: string | null;
}): { q: string; a: string } | null {
  if (!caAlwListed(input.stateCode, input.listedAsOf)) return null;
  const on = caAlwListedOn(input.listedAsOf);
  return {
    q: `Does ${input.name} take Medi-Cal through the Assisted Living Waiver?`,
    a: `Yes. The California Department of Health Care Services lists ${input.name} as an Assisted Living Waiver facility (list dated ${on}). ${CA_ALW_PAYS_NOTE}`,
  };
}

/**
 * The waiver homes among a hub's rows: California homes with a list date,
 * A to Z. `shown` is capped at CA_ALW_HUB_LIMIT; `count` is all of them.
 */
export function caAlwHubHomes<T extends { name: string; ca_alw_listed_as_of?: string | null }>(
  stateCode: string,
  rows: readonly T[],
  /** Sort by the name the page shows (the profile's display name). */
  displayName: (row: T) => string = (row) => row.name,
): { count: number; shown: T[]; listedAsOf: string | null } {
  const listed = rows
    .filter((row) => caAlwListed(stateCode, row.ca_alw_listed_as_of))
    .sort((a, b) => displayName(a).localeCompare(displayName(b)));
  const listedAsOf =
    listed.map((row) => row.ca_alw_listed_as_of as string).sort().at(-1) ?? null;
  return { count: listed.length, shown: listed.slice(0, CA_ALW_HUB_LIMIT), listedAsOf };
}
