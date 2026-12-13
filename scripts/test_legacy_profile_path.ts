/**
 * Why this exists:
 * Google still requests about 123 profile URLs in the old /{state}/{slug}
 * form, and they returned 404, wasting any links they earned. A published
 * home with that slug now gets a permanent redirect to its current profile.
 * An unpublished home, an unknown slug or an ambiguous match must stay 404:
 * redirecting those would send families to a page we chose not to list.
 *
 * Run: npm run test:legacy-profile
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import type { SupabaseClient } from "@supabase/supabase-js";
import { legacyProfilePath } from "../src/lib/facility/legacyProfilePath.ts";

type Row = { state_code: string; city_slug: string; slug: string; publishable: boolean };
function fake(rows: Row[], fail = false): SupabaseClient {
  const filters: Record<string, unknown> = {};
  const q = {
    select: () => q,
    eq: (k: string, v: unknown) => ((filters[k] = v), q),
    limit: async (n: number) =>
      fail
        ? { data: null, error: { message: "down" } }
        : {
            data: rows
              .filter((r) => Object.entries(filters).every(([k, v]) => r[k as keyof Row] === v))
              .slice(0, n),
            error: null,
          },
  };
  return { from: () => q } as unknown as SupabaseClient;
}
const rows: Row[] = [
  { state_code: "PA", city_slug: "bryn-mawr", slug: "bryn-mawr-village-148340", publishable: true },
  { state_code: "AZ", city_slug: "kingman", slug: "gems-assisted-living-llc-al12318", publishable: false },
];

(async () => {
  assert.equal(
    await legacyProfilePath(fake(rows), "pennsylvania", "bryn-mawr-village-148340"),
    "/pennsylvania/bryn-mawr/bryn-mawr-village-148340",
  );
  assert.equal(await legacyProfilePath(fake(rows), "arizona", "gems-assisted-living-llc-al12318"), null, "unpublished stays 404");
  assert.equal(await legacyProfilePath(fake(rows), "pennsylvania", "no-such-home"), null);
  assert.equal(await legacyProfilePath(fake(rows), "california", "bryn-mawr-village-148340"), null, "slug must be in that state");
  assert.equal(await legacyProfilePath(fake(rows, true), "pennsylvania", "bryn-mawr-village-148340"), null, "a read error keeps the 404");
  assert.equal(await legacyProfilePath(null, "pennsylvania", "bryn-mawr-village-148340"), null);

  const hub = readFileSync("src/app/[state]/[city]/page.tsx", "utf8");
  assert.match(hub, /if \(!source\.degraded\) \{\s*const legacy = await legacyProfilePath\(supabase, stateSlug, regionSlug\);\s*if \(legacy\) permanentRedirect\(legacy\);/);
  for (const f of ["src/app/library/medi-cal-and-memory-care/page.tsx", "src/app/not-found.tsx"]) {
    assert.doesNotMatch(readFileSync(f, "utf8"), /\/california\/san-jose"/, `${f}: no link to the empty San Jose hub`);
  }
  console.log("test_legacy_profile_path: ok");
})();
