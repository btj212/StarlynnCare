/**
 * Why these checks exist:
 * A Texas city stat block was labeled CDSS, "1 licensed homes" read as a
 * plural, and a city meta that already ended on a period still grew an
 * ellipsis. The source label has to be that state's regulator. One home
 * takes the singular. An ellipsis means the sentence was cut in the middle.
 *
 * Run: npx tsx scripts/test_city_copy_fixes.ts
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { pluralize } from "../src/lib/copy/pluralize.ts";
import {
  cityHubH1,
  cityHubLede,
  cityHubMetaDescription,
  cityHubTitle,
  cityDirectAnswer,
  cityGlanceStats,
} from "../src/lib/city-hub/copy.ts";
import type { CityHubGlance } from "../src/lib/city-hub/stats.ts";
import { clipMetaDescription } from "../src/lib/seo/meta.ts";
import { cityStatSource, getStateHubConfig } from "../src/lib/stateHubConfigs/index.ts";
import type { Region } from "../src/lib/regions.ts";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

const SLUGS = [
  "california",
  "oregon",
  "washington",
  "minnesota",
  "texas",
  "utah",
  "illinois",
  "pennsylvania",
  "arizona",
  "missouri",
  "colorado",
];

for (const slug of SLUGS) {
  const config = getStateHubConfig(slug);
  assert.ok(config, slug);
  assert.equal(cityStatSource(slug), config.regulatorAbbr, slug);
}
assert.deepEqual(
  SLUGS.filter((slug) => cityStatSource(slug) === "CDSS"),
  ["california"],
);
assert.equal(cityStatSource("texas"), "HHSC");
assert.equal(cityStatSource("oregon"), "Oregon DHS");
assert.equal(cityStatSource("arizona"), "ADHS");
assert.equal(cityStatSource("colorado"), "CDPHE");
assert.equal(cityStatSource("not-a-state"), "state");

const cityPage = readFileSync(path.join(ROOT, "src/app/[state]/[city]/page.tsx"), "utf8");
assert.match(cityPage, /cityStatSource\(/);
assert.doesNotMatch(cityPage, /ADHS \/ AZ Care Check|CDPHE \/ CMS|\? "CDSS"/);

function city(code: string, slug: string, name: string, stateSlug: string, stateName: string): Region {
  return {
    slug,
    name,
    kind: "city",
    citySlugs: [slug],
    state: { code, slug: stateSlug, name: stateName },
  } as Region;
}

const oakland = city("CA", "oakland", "Oakland", "california", "California");

assert.equal(pluralize(1, "licensed home"), "1 licensed home");
assert.equal(pluralize(2, "licensed home"), "2 licensed homes");
assert.equal(cityHubTitle(oakland, 1, { memoryCareCount: 0 }), "Oakland, CA: Licensing Inspection Records (1 Home)");
assert.equal(cityHubTitle(oakland, 2, { memoryCareCount: 0 }), "Oakland, CA: Licensing Inspection Records (2 Homes)");
assert.equal(cityHubH1(oakland, 1, 0), "Licensed homes in Oakland, CA: state licensing inspection records for 1 home");
assert.equal(cityHubH1(oakland, 2, 0), "Licensed homes in Oakland, CA: state licensing inspection records for 2 homes");
assert.equal(
  cityHubLede(1, 0, "CDSS", "CA"),
  "1 licensed home. Every citation comes from CDSS primary data.",
);
assert.equal(
  cityHubLede(2, 1, "CDSS", "CA"),
  "2 licensed homes, including 1 with memory care on record. Every citation comes from CDSS primary data.",
);
assert.equal(
  cityHubMetaDescription({
    region: oakland,
    listedCount: 1,
    withCitation: 0,
    regulatorAbbr: "CDSS",
    memoryCareCount: 0,
  }),
  "Compare 1 licensed home in Oakland by CDSS inspection record.",
);
assert.equal(
  cityHubMetaDescription({
    region: oakland,
    listedCount: 2,
    withCitation: 0,
    regulatorAbbr: "CDSS",
    memoryCareCount: 0,
  }),
  "Compare 2 licensed homes in Oakland by CDSS inspection record.",
);

const glance = {
  listedCount: 1,
  publishableCount: 1,
  excludedCount: 0,
  bedsTotal: 0,
  zipCount: 0,
  withCitation: 0,
  withCitationPct: 0,
  inspectionsLast12: 0,
  citationsLast12: 1,
  citationsPrior12: 0,
  citationsLast36: 1,
  seriousLast12: 0,
  homesWithSeriousLast12: 0,
  typeALast12: 0,
  homesWithTypeALast12: 0,
  newestInspection: null,
  severityMeasured: true,
  size: { lte6: 1, from7to10: 0, gte11: 0 },
  sdcCount: 0,
  pchCount: 1,
  alrCount: 0,
  dementiaLicenseCount: 0,
  ccrcCount: 0,
  topCitedLast12Name: null,
  topCitedLast12Count: 0,
} as CityHubGlance;
const answer = cityDirectAnswer({ region: oakland, glance, regulatorAbbr: "CDSS" });
assert.match(answer.a, /wrote 1 citation/);
assert.doesNotMatch(answer.a, /1 citations/);
const provo = city("UT", "provo", "Provo", "utah", "Utah");
const ut = cityDirectAnswer({ region: provo, glance, regulatorAbbr: "DLBC" });
assert.match(ut.a, /lists 1 licensed home/);
assert.doesNotMatch(ut.a, /1 licensed homes/);
const card = cityGlanceStats(oakland, glance, "CDSS")[0];
assert.equal(card?.n, "1");
assert.equal(card?.label, "licensed home listed in Oakland");
assert.equal(card?.src, "CDSS");

const short = "Compare 2 licensed homes in Oakland by CDSS inspection record.";
assert.equal(clipMetaDescription(short), short);
assert.equal(clipMetaDescription(short).includes("…"), false);

const first = "A listed California home holds an RCFE license.";
const long = `${first} ${"more words about the inspection record ".repeat(12)}`;
const clippedSentence = clipMetaDescription(long);
assert.equal(clippedSentence, first);
assert.equal(clippedSentence.endsWith("…"), false);

const mid = "word ".repeat(80).trim();
const clippedMid = clipMetaDescription(mid);
assert.equal(clippedMid.endsWith("…"), true);
assert.ok(clippedMid.length <= 160, String(clippedMid.length));
assert.equal(/\s…$/.test(clippedMid), false);

console.log("test_city_copy_fixes: ok");
