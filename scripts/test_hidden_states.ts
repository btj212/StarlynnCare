/**
 * Why this scan exists:
 * A state in HIDDEN_STATE_CODES must 404, stay out of the sitemap, and lose
 * its links. Texas was that state from Dec 4 2026 until its visit file was
 * loaded. The list is empty now, so Texas must be linked everywhere the other
 * states are, and the switch must still be wired in.
 *
 * Run: npx tsx scripts/test_hidden_states.ts
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createElement, type ReactNode } from "react";
import { prerender } from "react-dom/static";
import { AppRouterContext } from "next/dist/shared/lib/app-router-context.shared-runtime";
import Home from "../src/app/page";
import RatingsPage from "../src/app/memory-care-facility-ratings/page";
import WaArticle from "../src/app/washington/why-dshs-contract-isnt-a-quality-badge/page";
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

const TEXAS_PATHS = [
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

assert.deepEqual([...HIDDEN_STATE_CODES], []);
assert.equal(isHiddenState("texas"), false);
assert.equal(isHiddenState("TX"), false);
assert.equal(isHiddenState("california"), false);
assert.equal(isHiddenState("CA"), false);

const coveredCodes = COVERED_STATES.map((state) => state.code);
assert.equal(coveredCodes.includes("TX"), true);
assert.equal(coveredCodes.includes("CA"), true);
assert.equal(coveredCodes.includes("WA"), true);
assert.equal(coveredCodes.includes("AZ"), true);

for (const path of [...TEXAS_PATHS, ...PUBLIC_PATHS]) {
  assert.equal(isHiddenPublicPath(path), false, path);
}

// The switch still hides a state's pages, API and sitemap when one is listed.
(HIDDEN_STATE_CODES as string[]).push("TX");
for (const path of TEXAS_PATHS) assert.equal(isHiddenPublicPath(path), true, path);
for (const path of PUBLIC_PATHS) assert.equal(isHiddenPublicPath(path), false, path);
(HIDDEN_STATE_CODES as string[]).pop();

const stateLayout = readFileSync(new URL("../src/app/[state]/layout.tsx", import.meta.url), "utf8");
assert.match(stateLayout, /isHiddenState\(state\)/);
assert.match(stateLayout, /notFound\(\)/);
const texasLayout = readFileSync(new URL("../src/app/texas/layout.tsx", import.meta.url), "utf8");
assert.match(texasLayout, /isHiddenState\("TX"\)/);
assert.match(texasLayout, /notFound\(\)/);

const sitemap = collectStaticSitemapEntries().map((entry) => entry.loc);
assert.ok(sitemap.some((loc) => loc.endsWith("/texas")));
assert.ok(sitemap.some((loc) => loc.endsWith("/texas/type-a-b-c-licensing")));
assert.equal(sitemap.some((loc) => /\/tx(?:\/|$)/.test(loc)), false);
assert.ok(sitemap.some((loc) => loc.endsWith("/california")));
assert.ok(sitemap.some((loc) => loc.endsWith("/washington")));
assert.ok(sitemap.some((loc) => loc.endsWith("/arizona")));
assert.equal(
  COVERED_STATES.some((state) => state.slug === "texas"),
  true,
);

const footer = footerCareHomesSentence(COVERED_STATES.map((state) => state.name));
assert.equal(footer.includes("Texas"), true);
assert.equal(footer.includes("California"), true);
assert.equal(footer.includes("Washington"), true);
assert.equal(footer.includes("Arizona"), true);

const proxySource = readFileSync(new URL("../src/proxy.ts", import.meta.url), "utf8");
assert.equal(proxySource.includes("hiddenStateNotFound"), false);
assert.match(proxySource, /\/admin\/:path\*/);
assert.equal(proxySource.includes("(?!_next"), false);

function assertTexasHref(html: string, label: string): void {
  assert.equal(/href="\/texas(?:\/|")/.test(html), true, `${label} has no link to /texas`);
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
    assert.equal(sources.includes("/tx"), true);
    assert.equal(sources.includes("/tx/:path*"), true);
    assert.equal(sources.includes("/ca"), true);
    assert.equal(sources.includes("/wa"), true);
    assertTexasHref(homeHtml, "homepage");
    assertTexasHref(ratingsHtml, "ratings");
    assert.equal(homeHtml.includes("Pilot: TX"), false);
    assert.equal(homeHtml.includes("Texas Q2"), false);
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
