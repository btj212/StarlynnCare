/**
 * Why this check exists:
 * The Dec 21 2026 Search Console audit found city-hub snippets that still
 * used a banned ranking word, list URLs that split impressions from the
 * canonical hubs, and two library guides whose titles did not answer the
 * query. These assertions lock the template fixes without a database write.
 *
 * Run: npx tsx scripts/test_gsc_seo_template_fixes.ts
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { cityHubTitle, cityHubH1 } from "../src/lib/city-hub/copy.ts";
import { collectStaticSitemapEntries } from "../src/lib/sitemap/buildSitemapEntries.ts";
import {
  cityBrowseHubPath,
  cityBrowseIsFiltered,
  cityBrowsePageNumber,
  cityBrowseQueryText,
} from "../src/lib/seo/cityBrowse.ts";
import {
  stateBrowseHubPath,
  stateBrowseIsFiltered,
  stateBrowseQueryText,
} from "../src/lib/seo/stateBrowse.ts";
import { firstSearchParam } from "../src/lib/seo/searchParam.ts";
import type { Region } from "../src/lib/regions.ts";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

const gilbert = {
  slug: "gilbert",
  name: "Gilbert",
  kind: "city",
  citySlugs: ["gilbert"],
  state: { code: "AZ", slug: "arizona", name: "Arizona" },
} as Region;

const gilbertTitle = cityHubTitle(gilbert, 79);
assert.equal(gilbertTitle, "Gilbert, AZ: Licensing Inspection Records (79 Homes)");
assert.doesNotMatch(gilbertTitle, /\bBest\b|\bTop-Rated\b|Home Inspections?/i);
assert.ok(gilbertTitle.length <= 60, gilbertTitle);
assert.match(cityHubH1(gilbert, 79), /state licensing inspection records/);

assert.equal(cityBrowseIsFiltered({}), false);
assert.equal(cityBrowseHubPath("colorado", "aurora"), "/colorado/aurora");
assert.equal(cityBrowseHubPath("colorado", "colorado-springs"), "/colorado/colorado-springs");
assert.equal(stateBrowseIsFiltered({}), false);
assert.equal(stateBrowseIsFiltered({ q: "sunrise" }), true);
assert.equal(stateBrowseHubPath("utah"), "/utah");

// Repeated ?q= arrives as string[]. Taking .trim() on the array used to 500.
assert.equal(firstSearchParam(["a", "b"]), "a");
assert.equal(firstSearchParam(["", ""]), "");
assert.equal(firstSearchParam(["", "oak"]), "oak");
assert.equal(stateBrowseQueryText({ q: ["a", "b"] }), "a");
assert.equal(stateBrowseIsFiltered({ q: ["a", "b"] }), true);
assert.equal(stateBrowseIsFiltered({ q: ["", ""] }), false);
assert.equal(stateBrowseQueryText({ q: ["", "oak"] }), "oak");
assert.equal(stateBrowseIsFiltered({ q: ["", "oak"] }), true);
assert.equal(cityBrowseQueryText({ q: ["a", "b"] }), "a");
assert.equal(cityBrowseIsFiltered({ q: ["", ""] }), false);
assert.equal(cityBrowseIsFiltered({ q: ["", "oak"] }), true);
assert.equal(cityBrowsePageNumber(["2", "9"]), 2);
assert.equal(cityBrowseIsFiltered({ homes: ["", "small"] }), true);

const sitemapLocs = collectStaticSitemapEntries().map((entry) => entry.loc);
assert.equal(
  sitemapLocs.some((loc) => /\/facilities(?:$|\?)/.test(new URL(loc).pathname)),
  false,
  "static sitemap must not list /facilities URLs",
);

const templateFiles = [
  "src/lib/city-hub/copy.ts",
  "src/lib/seo/meta.ts",
  "src/app/[state]/[city]/page.tsx",
  "src/app/[state]/page.tsx",
  "src/app/california/page.tsx",
  "src/app/[state]/[city]/[facility]/inspections/page.tsx",
  "src/app/library/medi-cal-and-memory-care/page.tsx",
  "src/app/library/type-a-vs-type-b-deficiencies-explained/page.tsx",
];
for (const rel of templateFiles) {
  const text = readFileSync(path.join(ROOT, rel), "utf8");
  assert.doesNotMatch(text, /\bBest Memory Care\b|\bTop-Rated\b|\bHome Inspections\b/i, rel);
  assert.doesNotMatch(text, /(?<!care )\bHome Inspection\b/i, rel);
}

const mediCal = readFileSync(path.join(ROOT, "src/app/library/medi-cal-and-memory-care/page.tsx"), "utf8");
assert.match(mediCal, /Does Medi-Cal Cover Memory Care in California\?/);
assert.match(mediCal, /California Medi-Cal does not pay RCFE room and board/);
assert.match(mediCal, /DIRECT_ANSWER/);
assert.match(mediCal, /Assisted Living Waiver/);

const typeAb = readFileSync(
  path.join(ROOT, "src/app/library/type-a-vs-type-b-deficiencies-explained/page.tsx"),
  "utf8",
);
assert.match(typeAb, /Type A vs Type B RCFE Citations in California/);
assert.match(typeAb, /immediate risk to health, safety, or personal rights/);
assert.match(typeAb, /Type A/);
assert.match(typeAb, /Type B/);

const stateBrowse = readFileSync(path.join(ROOT, "src/app/[state]/facilities/page.tsx"), "utf8");
assert.match(stateBrowse, /permanentRedirect\(stateBrowseHubPath/);
assert.match(stateBrowse, /robots: \{ index: false, follow: true \}/);
assert.match(stateBrowse, /q\?: SearchParamValue/);

const cityBrowse = readFileSync(path.join(ROOT, "src/app/[state]/[city]/facilities/page.tsx"), "utf8");
assert.match(cityBrowse, /permanentRedirect\(cityBrowseHubPath/);
assert.match(cityBrowse, /robots: \{ index: false, follow: true \}/);
assert.match(cityBrowse, /cityBrowseQueryText/);
assert.doesNotMatch(cityBrowse, /\(query\.q \?\? ""\)\.trim\(\)/);

const browseLoader = readFileSync(
  path.join(ROOT, "src/lib/facility/loadStateFacilitiesBrowse.ts"),
  "utf8",
);
assert.match(browseLoader, /unstable_cache/);
assert.match(browseLoader, /STATE_BROWSE_REVALIDATE_SECONDS = 21600/);
assert.match(browseLoader, /state-facilities-browse/);
assert.match(browseLoader, /revalidate: STATE_BROWSE_REVALIDATE_SECONDS/);

const stateHubCtaFiles = [
  "src/components/state-hub/StateHubSections.tsx",
  "src/components/state-hub/HeroFacilitySearch.tsx",
  "src/components/state-hub/StateHubRegulatorLookup.tsx",
  "src/components/mobile/MobileStateHubView.tsx",
  "src/app/california/page.tsx",
  "src/app/[state]/page.tsx",
];
for (const rel of stateHubCtaFiles) {
  const text = readFileSync(path.join(ROOT, rel), "utf8");
  assert.match(text, /#browse/, rel);
  assert.doesNotMatch(
    text,
    /ctaHref=\{`\/\$\{state(?:Slug|\.slug)\}`\}|ctaHref="\/california"|href=\{`\/\$\{stateSlug\}`\}/,
    rel,
  );
}
const stateHubBrowse = readFileSync(
  path.join(ROOT, "src/components/state-hub/StateHubBrowse.tsx"),
  "utf8",
);
assert.match(stateHubBrowse, /id="browse"/);
assert.doesNotMatch(stateHubBrowse, /viewAllHref/);
const mobileHub = readFileSync(
  path.join(ROOT, "src/components/mobile/MobileStateHubView.tsx"),
  "utf8",
);
assert.match(mobileHub, /id="browse-mobile"/);
assert.match(mobileHub, /href="#browse-mobile"/);
assert.doesNotMatch(mobileHub, /href="#browse"/);

console.log("gsc seo template fix checks passed");
