/**
 * State browse URL (`/{state}/facilities`) vs the state hub.
 *
 * Search Console was splitting impressions between `/{state}/facilities` and
 * `/{state}`. The hub is the canonical state URL. Unfiltered `/facilities`
 * 308s there. A name search (`?q=`) stays on `/facilities` so the list UI
 * remains usable, noindex, with the hub as canonical.
 */

import { firstSearchParam, type SearchParamValue } from "./searchParam";

export type StateBrowseQuery = {
  q?: SearchParamValue;
};

/** Normalized name search from `?q=`, including repeated keys. */
export function stateBrowseQueryText(query: StateBrowseQuery): string {
  return firstSearchParam(query.q);
}

/** True when the browse URL carries a name search. */
export function stateBrowseIsFiltered(query: StateBrowseQuery): boolean {
  return stateBrowseQueryText(query).length > 0;
}

export function stateBrowseHubPath(stateSlug: string): string {
  return `/${stateSlug}`;
}
