import { CHULA_VISTA } from "./chula-vista";
import { DUBLIN_PLEASANTON } from "./dublin-pleasanton";
import { EL_CAJON } from "./el-cajon";
import { HEMET } from "./hemet";
import { LONG_BEACH } from "./long-beach";
import { NORTH_ORANGE_COUNTY } from "./north-orange-county";
import { OAKLAND } from "./oakland";
import { SACRAMENTO } from "./sacramento";
import { SAN_CLEMENTE } from "./san-clemente";
import { SAN_MATEO_COUNTY } from "./san-mateo-county";
import { SANTA_CLARITA } from "./santa-clarita";
import type { LocalReport } from "./types";
import { VENTURA_COUNTY } from "./ventura-county";

/** One entry per published area. The route, the sitemap and every link to a report read this list, A to Z by area. */
export const LOCAL_REPORTS: LocalReport[] = [
  LONG_BEACH,
  CHULA_VISTA,
  DUBLIN_PLEASANTON,
  EL_CAJON,
  HEMET,
  NORTH_ORANGE_COUNTY,
  OAKLAND,
  SACRAMENTO,
  SAN_CLEMENTE,
  SAN_MATEO_COUNTY,
  SANTA_CLARITA,
  VENTURA_COUNTY,
].sort((a, b) => a.area.localeCompare(b.area));

export const getLocalReport = (slug: string) => LOCAL_REPORTS.find((r) => r.slug === slug);

export const localReportPath = (report: LocalReport) => `/reports/local/${report.slug}`;

/**
 * Reports that cover at least one home in these cities. Reads the state and
 * city from each home's page on this site, so Dublin, Pennsylvania does not
 * get the Dublin, California report.
 */
export function localReportsForCities(stateSlug: string, citySlugs: ReadonlyArray<string>): LocalReport[] {
  const prefixes = citySlugs.map((city) => `/${stateSlug}/${city}/`);
  return LOCAL_REPORTS.filter((report) =>
    report.homes.some((home) => prefixes.some((prefix) => home.href?.startsWith(prefix))),
  );
}
