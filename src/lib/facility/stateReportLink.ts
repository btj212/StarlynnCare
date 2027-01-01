/**
 * Where a visit's "official report" link goes.
 *
 * California serves a report by its position in the home's list
 * (`FacilityReports?facNum=X&inx=N`). The state renumbers that list when it
 * posts, replaces or drops a report, so a stored position can open a different
 * report. The home's public page lists every report by date and keeps its
 * address, so California links go there. Other states store an address for the
 * report itself and are left alone.
 */

import { ONLINE_STATES } from "@/lib/states/online";

const ONLINE = Object.values(ONLINE_STATES);

/** Stored on Texas visits, which have no page of their own. A search form is not a report. */
const HHSC_SEARCH = "https://tulip.hhs.texas.gov/TULIP/s/ltc-provider-search";

const CDSS_HOST = "www.ccld.dss.ca.gov";

/** The state's public page for one California home. */
export function cdssHomePage(licenseNumber: string): string {
  return `https://${CDSS_HOST}/carefacilitysearch/FacDetail/${encodeURIComponent(licenseNumber.trim())}`;
}

export type StateReportLink = {
  href: string;
  /** False when the link opens the home's page and the reader picks the report by date. */
  opensReport: boolean;
};

export function stateReportLink(sourceUrl: string | null | undefined): StateReportLink | null {
  const href = sourceUrl?.trim();
  if (!href || href === HHSC_SEARCH) return null;
  if (ONLINE.some((state) => state.searchPages?.includes(href))) return null;
  let url: URL;
  try {
    url = new URL(href);
  } catch {
    return { href, opensReport: true };
  }
  if (ONLINE.some((state) => state.homePageHosts?.includes(url.hostname))) return { href, opensReport: false };
  const license = url.searchParams.get("facNum")?.trim();
  const isListPosition =
    url.hostname === CDSS_HOST &&
    url.pathname.toLowerCase() === "/transparencyapi/api/facilityreports" &&
    url.searchParams.has("inx");
  if (!isListPosition || !license) return { href, opensReport: true };
  return { href: cdssHomePage(license), opensReport: false };
}
