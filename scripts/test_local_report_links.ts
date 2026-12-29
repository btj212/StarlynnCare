/**
 * Why this exists:
 * City and county pages find their local inspection reports by matching the
 * home pages each report links. If a home's URL or a region's city list
 * changes, a report can lose its links, or show on the wrong city's page,
 * and the type check and build still pass.
 *
 * Run: npm run test:local-report-links
 */
import assert from "node:assert/strict";
import { LOCAL_REPORTS, localReportsForCities } from "../src/lib/content/reports/local";
import { regionFromSlug } from "../src/lib/regions";

function reportsOn(stateSlug: string, regionSlug: string): string[] {
  const region = regionFromSlug(stateSlug, regionSlug);
  assert.ok(region, `${stateSlug}/${regionSlug} is not a region`);
  return localReportsForCities(stateSlug, region.citySlugs).map((r) => r.slug);
}

// One city, one report.
assert.deepEqual(reportsOn("california", "long-beach"), ["long-beach"]);

// A report on two cities shows on both.
assert.deepEqual(reportsOn("california", "dublin"), ["dublin-pleasanton"]);
assert.deepEqual(reportsOn("california", "pleasanton"), ["dublin-pleasanton"]);

// A county shows every report on its cities.
assert.deepEqual(reportsOn("california", "los-angeles-county"), ["long-beach", "santa-clarita"]);

// A city with the same name in another state gets nothing.
assert.deepEqual(localReportsForCities("pennsylvania", ["dublin"]), []);

// No report, no link. San Diego is not Chula Vista or El Cajon.
assert.deepEqual(reportsOn("california", "san-diego"), []);

// Every report has at least one page that links to it.
for (const report of LOCAL_REPORTS) {
  assert.ok(
    report.homes.some((home) => {
      const [, state, city] = home.href?.split("/") ?? [];
      return city && localReportsForCities(state, [city]).includes(report);
    }),
    `${report.slug} has no city page linking to it`,
  );
}

console.log("local report links: ok");
