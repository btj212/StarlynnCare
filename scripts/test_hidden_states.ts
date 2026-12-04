/**
 * Why this scan exists:
 * Texas inspection data is too thin to publish. While "TX" is in
 * HIDDEN_STATE_CODES, Texas URLs must 404, stay out of the sitemap, and
 * not be linked from the pages families still see. Other states stay listed.
 *
 * Run: npx tsx scripts/test_hidden_states.ts
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createElement, type ReactNode } from "react";
import { prerender } from "react-dom/static";
import { NextRequest } from "next/server";
import { AppRouterContext } from "next/dist/shared/lib/app-router-context.shared-runtime";
import Home from "../src/app/page";
import RatingsPage from "../src/app/memory-care-facility-ratings/page";
import WaArticle from "../src/app/washington/why-dshs-contract-isnt-a-quality-badge/page";
import { hiddenStateNotFound } from "../src/lib/hiddenStateNotFound";
import { collectStaticSitemapEntries } from "../src/lib/sitemap/buildSitemapEntries";
import nextConfig from "../next.config";
import {
  COVERED_STATES,
  footerCareHomesSentence,
  HIDDEN_STATE_CODES,
  isHiddenPublicPath,
  isHiddenState,
} from "../src/lib/states";

const TEXAS_PROFILE =
  "/texas/san-antonio/alzheimer-s-care-and-research-center-foundation-148715";

const HIDDEN_PATHS = [
  "/texas",
  "/texas/guides",
  "/texas/facilities",
  "/texas/type-a-b-c-licensing",
  "/texas/san-antonio",
  "/texas/bexar-county",
  TEXAS_PROFILE,
  `${TEXAS_PROFILE}/inspections`,
  "/tx",
  "/tx/san-antonio",
  "/api/facilities/texas",
  "/api/facilities/texas/lookup",
  "/sitemap-facilities-texas.xml",
  "/sitemap-facilities/texas",
];

const PUBLIC_PATHS = ["/", "/california", "/washington", "/arizona", "/api/facilities/california"];

assert.deepEqual([...HIDDEN_STATE_CODES], ["TX"]);
assert.equal(isHiddenState("texas"), true);
assert.equal(isHiddenState("tx"), true);
assert.equal(isHiddenState("TX"), true);
assert.equal(isHiddenState("california"), false);
assert.equal(isHiddenState("CA"), false);

const coveredCodes = COVERED_STATES.map((state) => state.code);
assert.equal(coveredCodes.includes("TX"), false);
assert.equal(coveredCodes.includes("CA"), true);
assert.equal(coveredCodes.includes("WA"), true);
assert.equal(coveredCodes.includes("AZ"), true);

for (const path of HIDDEN_PATHS) {
  assert.equal(isHiddenPublicPath(path), true, path);
  const response = hiddenStateNotFound(new NextRequest(`http://localhost${path}`));
  assert.ok(response, path);
  const rewrite = response.headers.get("x-middleware-rewrite") ?? "";
  assert.match(rewrite, /\/hidden-state$/, path);
}

for (const path of PUBLIC_PATHS) {
  assert.equal(isHiddenPublicPath(path), false, path);
  assert.equal(hiddenStateNotFound(new NextRequest(`http://localhost${path}`)), null, path);
}

const sitemap = collectStaticSitemapEntries().map((entry) => entry.loc);
const texasSitemap = sitemap.filter((loc) => /\/texas(?:\/|$)/.test(loc) || /\/tx(?:\/|$)/.test(loc));
assert.deepEqual(texasSitemap, []);
assert.ok(sitemap.some((loc) => loc.endsWith("/california")));
assert.ok(sitemap.some((loc) => loc.endsWith("/washington")));
assert.ok(sitemap.some((loc) => loc.endsWith("/arizona")));
assert.equal(
  COVERED_STATES.some((state) => state.slug === "texas"),
  false,
);

const footer = footerCareHomesSentence(COVERED_STATES.map((state) => state.name));
assert.equal(footer.includes("Texas"), false);
assert.equal(footer.includes("California"), true);
assert.equal(footer.includes("Washington"), true);
assert.equal(footer.includes("Arizona"), true);

const proxySource = readFileSync(new URL("../src/proxy.ts", import.meta.url), "utf8");
const hiddenCalls = proxySource.match(/hiddenStateNotFound\(req\)/g) ?? [];
assert.equal(hiddenCalls.length, 2, "both proxy branches must 404 hidden states");

function assertNoTexasHref(html: string, label: string): void {
  assert.equal(/href="\/texas(?:\/|")/.test(html), false, `${label} links to /texas`);
  assert.equal(/href="\/tx(?:\/|")/.test(html), false, `${label} links to /tx`);
}

const router = {
  back() {},
  forward() {},
  refresh() {},
  push() {},
  replace() {},
  prefetch() {},
};

async function htmlOf(node: ReactNode): Promise<string> {
  const { prelude } = await prerender(
    createElement(AppRouterContext.Provider, { value: router as never }, node),
  );
  return new Response(prelude).text();
}

const redirectsPromise =
  typeof nextConfig.redirects === "function"
    ? nextConfig.redirects()
    : Promise.resolve([]);

Promise.all([
  htmlOf(createElement(Home)),
  htmlOf(createElement(RatingsPage)),
  htmlOf(createElement(WaArticle)),
  redirectsPromise,
])
  .then(([homeHtml, ratingsHtml, waHtml, redirects]) => {
    const sources = redirects.map((redirect) => redirect.source);
    assert.equal(sources.includes("/tx"), false);
    assert.equal(sources.includes("/tx/:path*"), false);
    assert.equal(sources.includes("/ca"), true);
    assert.equal(sources.includes("/wa"), true);
    assertNoTexasHref(homeHtml, "homepage");
    assertNoTexasHref(ratingsHtml, "ratings");
    assertNoTexasHref(waHtml, "washington article");
    assert.equal(homeHtml.includes("Pilot: TX"), false);
    assert.equal(homeHtml.includes("Texas Q2"), false);
    assert.equal(homeHtml.includes("11 STATES"), false);
    assert.equal(ratingsHtml.includes("Browse Texas facilities"), false);
    assert.equal(waHtml.includes("Texas Alzheimer Certification"), true);
    assert.equal(homeHtml.includes('href="/california"'), true);
    assert.equal(homeHtml.includes('href="/washington"'), true);
    assert.equal(homeHtml.includes('href="/arizona"'), true);
    console.log("hidden state checks passed");
  })
  .catch((error: unknown) => {
    console.error(error);
    process.exit(1);
  });
