/**
 * State browse URL (`/{state}/facilities`) vs the state hub.
 *
 * Search Console was splitting impressions between `/{state}/facilities` and
 * `/{state}`. The hub is the canonical state URL. Unfiltered `/facilities`
 * 308s there. A name search (`?q=`) stays on `/facilities` so the list UI
 * remains usable, noindex, with the hub as canonical.
 */

export type StateBrowseQuery = {
  q?: string;
};

/** True when the browse URL carries a name search. */
export function stateBrowseIsFiltered(query: StateBrowseQuery): boolean {
  return (query.q ?? "").trim().length > 0;
}

export function stateBrowseHubPath(stateSlug: string): string {
  return `/${stateSlug}`;
}
