/**
 * Why this check exists:
 * Three live Pennsylvania personal-care-home guides were missing from the
 * static sitemap, so search engines were not asked to recrawl them with the
 * other Pennsylvania guides. Each path must stay in collectStaticSitemapEntries().
 *
 * Run: npx tsx scripts/test_static_sitemap_pa_guides.ts
 */
import assert from "node:assert/strict";
import { collectStaticSitemapEntries } from "../src/lib/sitemap/buildSitemapEntries.ts";
import { SITE_ORIGIN } from "../src/lib/seo/canonical.ts";

const PA_GUIDE_PATHS = [
  "/pennsylvania/personal-care-home-cost",
  "/pennsylvania/what-is-a-personal-care-home",
  "/pennsylvania/personal-care-home-vs-assisted-living",
] as const;

const entries = collectStaticSitemapEntries();
const byLoc = new Map(entries.map((entry) => [entry.loc, entry]));

for (const path of PA_GUIDE_PATHS) {
  const loc = `${SITE_ORIGIN}${path}`;
  const entry = byLoc.get(loc);
  assert.ok(entry, `${path} is missing from the static sitemap`);
  assert.equal(entry.priority, "0.78", `${path} should use the Pennsylvania guide priority`);
  assert.equal(entry.changefreq, "monthly", `${path} should use the Pennsylvania guide changefreq`);
}

console.log("static sitemap Pennsylvania guide checks passed");
