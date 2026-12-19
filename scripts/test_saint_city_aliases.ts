/**
 * saint-* / st-* city aliases stay an explicit per-state map.
 * A blanket saint- → st- rewrite would move oregon/saint-helens,
 * utah/saint-george, and missouri/saint-james, which must stay put.
 *
 * Canonical st-* hubs and profiles must still resolve while DB rows
 * keep the saint-* slug, and sitemaps / state hubs must emit one city.
 *
 * Run: npx tsx scripts/test_saint_city_aliases.ts
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import nextConfig from "../next.config.ts";
import {
  SAINT_CITY_ALIASES,
  canonicalCitySlug,
  citySlugGroup,
  saintCityAliasRedirects,
} from "../src/lib/redirects/saintCityAliases.ts";
import { facilityProfilePath } from "../src/lib/seo/paths.ts";

const EXPECTED: Array<{
  stateSlug: string;
  stateCode: string;
  fromCitySlug: string;
  toCitySlug: string;
}> = [
  { stateSlug: "minnesota", stateCode: "MN", fromCitySlug: "saint-anthony", toCitySlug: "st-anthony" },
  { stateSlug: "minnesota", stateCode: "MN", fromCitySlug: "saint-paul", toCitySlug: "st-paul" },
  { stateSlug: "missouri", stateCode: "MO", fromCitySlug: "saint-charles", toCitySlug: "st-charles" },
  { stateSlug: "missouri", stateCode: "MO", fromCitySlug: "saint-louis", toCitySlug: "st-louis" },
  { stateSlug: "pennsylvania", stateCode: "PA", fromCitySlug: "saint-marys", toCitySlug: "st-marys" },
  { stateSlug: "pennsylvania", stateCode: "PA", fromCitySlug: "upper-saint-clair", toCitySlug: "upper-st-clair" },
];

assert.equal(SAINT_CITY_ALIASES.length, 6);

const sources = new Set<string>();
const dests = new Set<string>();
for (const expected of EXPECTED) {
  const row = SAINT_CITY_ALIASES.find(
    (item) =>
      item.stateSlug === expected.stateSlug && item.fromCitySlug === expected.fromCitySlug,
  );
  assert.ok(row, `missing pair ${expected.stateSlug}/${expected.fromCitySlug}`);
  assert.equal(row?.stateCode, expected.stateCode);
  assert.equal(row?.toCitySlug, expected.toCitySlug);
  assert.notEqual(expected.fromCitySlug, expected.toCitySlug);

  assert.equal(canonicalCitySlug(expected.stateSlug, expected.fromCitySlug), expected.toCitySlug);
  assert.equal(canonicalCitySlug(expected.stateCode, expected.fromCitySlug), expected.toCitySlug);
  assert.equal(canonicalCitySlug(expected.stateCode.toLowerCase(), expected.fromCitySlug), expected.toCitySlug);
  assert.equal(canonicalCitySlug(expected.stateSlug.toUpperCase(), expected.fromCitySlug), expected.toCitySlug);
  assert.equal(canonicalCitySlug(expected.stateSlug, expected.toCitySlug), expected.toCitySlug);

  const group = citySlugGroup(expected.stateSlug, expected.toCitySlug);
  assert.deepEqual(group, [expected.toCitySlug, expected.fromCitySlug]);
  assert.deepEqual(citySlugGroup(expected.stateCode, expected.fromCitySlug), group);

  const sourceKey = `${expected.stateSlug}/${expected.fromCitySlug}`;
  const destKey = `${expected.stateSlug}/${expected.toCitySlug}`;
  assert.ok(!sources.has(sourceKey), `duplicate source ${sourceKey}`);
  sources.add(sourceKey);
  dests.add(destKey);
}
for (const dest of dests) {
  assert.ok(!sources.has(dest), `chain or cycle through ${dest}`);
}

const UNTOUCHED: Array<[string, string]> = [
  ["oregon", "saint-helens"],
  ["OR", "saint-helens"],
  ["utah", "saint-george"],
  ["UT", "saint-george"],
  ["missouri", "saint-james"],
  ["MO", "saint-james"],
  ["Missouri", "saint-james"],
];
for (const [state, city] of UNTOUCHED) {
  assert.equal(canonicalCitySlug(state, city), city, `${state}/${city} must stay unchanged`);
  assert.deepEqual(citySlugGroup(state, city), [city]);
}

assert.equal(
  facilityProfilePath("missouri", "saint-louis", "example-home"),
  "/missouri/st-louis/example-home",
);
assert.equal(
  facilityProfilePath("oregon", "saint-helens", "example-home"),
  "/oregon/saint-helens/example-home",
);

async function assertRedirects(): Promise<void> {
  const generated = saintCityAliasRedirects();
  assert.equal(generated.length, EXPECTED.length * 2 * 3);
  for (const rule of generated) {
    assert.equal(rule.permanent, true);
  }

  const redirects = (await nextConfig.redirects?.()) ?? [];
  for (const expected of EXPECTED) {
    for (const prefix of [expected.stateSlug, expected.stateCode.toLowerCase()]) {
      const hub = redirects.find((r) => r.source === `/${prefix}/${expected.fromCitySlug}`);
      assert.ok(hub, `missing hub redirect for /${prefix}/${expected.fromCitySlug}`);
      assert.equal(hub?.destination, `/${expected.stateSlug}/${expected.toCitySlug}`);
      assert.equal(hub?.permanent, true);

      const facilities = redirects.find(
        (r) => r.source === `/${prefix}/${expected.fromCitySlug}/facilities`,
      );
      assert.ok(facilities, `missing /facilities redirect for /${prefix}/${expected.fromCitySlug}`);
      assert.equal(facilities?.destination, `/${expected.stateSlug}/${expected.toCitySlug}`);
      assert.equal(facilities?.permanent, true);

      const nested = redirects.find(
        (r) => r.source === `/${prefix}/${expected.fromCitySlug}/:path*`,
      );
      assert.ok(nested, `missing /:path* redirect for /${prefix}/${expected.fromCitySlug}`);
      assert.equal(nested?.destination, `/${expected.stateSlug}/${expected.toCitySlug}/:path*`);
      assert.equal(nested?.permanent, true);
    }
  }

  const saintSources = new Set(
    redirects
      .filter((r) => /\/saint-|\/upper-saint-clair/.test(r.source))
      .map((r) => r.source),
  );
  for (const rule of redirects) {
    if (!saintSources.has(rule.source)) continue;
    assert.ok(
      !saintSources.has(rule.destination.split("/:")[0] ?? rule.destination),
      `saint redirect destination is itself a saint source: ${rule.destination}`,
    );
  }
}

function foldCityCounts(
  state: string,
  rows: Array<{ city_slug: string }>,
): Map<string, number> {
  const counts = new Map<string, number>();
  for (const row of rows) {
    const slug = canonicalCitySlug(state, row.city_slug);
    counts.set(slug, (counts.get(slug) ?? 0) + 1);
  }
  return counts;
}

const missouriFold = foldCityCounts("MO", [
  { city_slug: "saint-louis" },
  { city_slug: "st-louis" },
  { city_slug: "saint-louis" },
  { city_slug: "saint-james" },
]);
assert.equal(missouriFold.get("st-louis"), 3);
assert.equal(missouriFold.get("saint-louis"), undefined);
assert.equal(missouriFold.get("saint-james"), 1);
assert.equal(
  [...missouriFold.keys()].some((slug) => slug.startsWith("saint-") && slug !== "saint-james"),
  false,
);

const sitemapSrc = readFileSync("src/lib/sitemap/buildSitemapEntries.ts", "utf8");
assert.match(sitemapSrc, /canonicalCitySlug\(stateCode, r\.city_slug\)/);
assert.match(sitemapSrc, /canonicalCitySlug\(stateCode, f\.city_slug\)/);
assert.doesNotMatch(
  sitemapSrc,
  /\$\{SITE_ORIGIN\}\/\$\{stateSlug\}\/\$\{f\.city_slug\}\/\$\{f\.slug\}/,
);

const stateHubSrc = readFileSync("src/lib/data/stateHub.ts", "utf8");
assert.match(stateHubSrc, /canonicalCitySlug\(stateCode, row\.city_slug\)/);

const statePageSrc = readFileSync("src/app/[state]/page.tsx", "utf8");
assert.match(statePageSrc, /canonicalCitySlug\(state\.code, row\.city_slug\)/);

const cityCountsSrc = readFileSync("src/lib/facility/stateCityCounts.ts", "utf8");
assert.match(cityCountsSrc, /canonicalCitySlug\(stateCode, row\.city_slug\)/);

const profileSrc = readFileSync("src/lib/facility/loadFacilityProfile.ts", "utf8");
assert.match(profileSrc, /citySlugGroup\(stateCode, citySlug\)/);
assert.match(profileSrc, /canonicalCitySlug\(state\.code, rawFacility\.city_slug\)/);

const hubSrc = readFileSync("src/lib/city-hub/loadCityHubSource.ts", "utf8");
assert.match(hubSrc, /expandCitySlugs/);

const confirmSrc = readFileSync("src/app/[state]/[city]/[facility]/confirm/page.tsx", "utf8");
assert.match(confirmSrc, /citySlugGroup\(state\.code, citySlug\)/);

assertRedirects()
  .then(() => {
    console.log(`saint city aliases ok (${SAINT_CITY_ALIASES.length} pairs)`);
  })
  .catch((err: unknown) => {
    console.error(err);
    process.exit(1);
  });
