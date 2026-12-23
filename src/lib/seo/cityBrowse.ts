/**
 * City browse URL (`/{state}/{city}/facilities`) vs the city hub.
 *
 * Google was indexing both: the hub and the unfiltered browse page returned
 * 200 and competed (San Diego browse 379 impressions vs hub 43). The hub is
 * the canonical city URL — it already lists every home A to Z. Unfiltered
 * `/facilities` 308s there. Search, pagination, and the small-homes filter
 * stay on `/facilities` so those tools remain usable, noindex, with the hub
 * as canonical.
 */

import { firstSearchParam, type SearchParamValue } from "./searchParam";

export type CityBrowseQuery = {
  page?: SearchParamValue;
  q?: SearchParamValue;
  homes?: SearchParamValue;
};

export function cityBrowseQueryText(query: CityBrowseQuery): string {
  return firstSearchParam(query.q);
}

export function cityBrowseHomesFilter(query: CityBrowseQuery): string {
  return firstSearchParam(query.homes);
}

export function cityBrowsePageNumber(value: SearchParamValue): number {
  const parsed = Number.parseInt(firstSearchParam(value) || "1", 10);
  return Number.isFinite(parsed) && parsed > 0 ? parsed : 1;
}

/** True when the browse URL carries a search, page, or size filter. */
export function cityBrowseIsFiltered(query: CityBrowseQuery): boolean {
  const page = cityBrowsePageNumber(query.page);
  const q = cityBrowseQueryText(query);
  return page > 1 || q.length > 0 || cityBrowseHomesFilter(query) === "small";
}

export function cityBrowseHubPath(stateSlug: string, regionSlug: string): string {
  return `/${stateSlug}/${regionSlug}`;
}
