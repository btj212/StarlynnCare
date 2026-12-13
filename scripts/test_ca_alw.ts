/**
 * Why this exists:
 * The Medi-Cal library page ranks for "medi-cal assisted living facilities"
 * and "assisted living facilities that accept medi-cal", but no page said
 * which homes take the waiver. DHCS publishes its Assisted Living Waiver
 * list, and a matched California home now carries a badge and a FAQ answer
 * that name DHCS and the list date.
 *
 * A home not on the list, or not matched, says nothing. An unmatched home
 * may still take the waiver, so absence must never read as "no". A badge
 * outside California would be invented.
 *
 * Run: npm run test:ca-alw
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import {
  CA_ALW_HUB_LIMIT,
  CA_ALW_PAYS_NOTE,
  CA_ALW_SOURCE_URL,
  caAlwBadgeTitle,
  caAlwHubHomes,
  caAlwFaqPair,
  caAlwListed,
  caAlwListedOn,
} from "../src/lib/facility/caAlw.ts";
import { CA_ALW_OTHER_GROUP, caAlwHomeDisplayName, groupCaAlwHomes, type CaAlwHome } from "../src/lib/facility/loadCaAlwHomes.ts";
import { buildFacilityFaqPairs, type FacilityFaqInput } from "../src/lib/seo/schema.ts";

assert.equal(caAlwListedOn("2026-03-03"), "March 3, 2026");
assert.equal(caAlwListedOn("not a date"), null);

assert.equal(caAlwListed("CA", "2026-03-03"), true);
assert.equal(caAlwListed("CA", null), false, "unmatched homes get no badge");
assert.equal(caAlwListed("OR", "2026-03-03"), false, "the DHCS list covers California only");

assert.match(caAlwBadgeTitle("2026-03-03"), /DHCS lists this home .*March 3, 2026/);
assert.match(CA_ALW_SOURCE_URL, /^https:\/\/www\.dhcs\.ca\.gov\//, "the badge links to the regulator's own list");

const yes = caAlwFaqPair({ name: "Example Home", stateCode: "CA", listedAsOf: "2026-03-03" });
assert.ok(yes);
assert.match(yes.a, /^Yes\. The California Department of Health Care Services lists Example Home/);
assert.match(yes.a, /not room and board/, "the answer says what the waiver does not pay");
assert.equal(caAlwFaqPair({ name: "Example Home", stateCode: "CA", listedAsOf: null }), null, "never a no");

const base: FacilityFaqInput = {
  facilityName: "Example Home",
  stateName: "California",
  stateCode: "CA",
  pageUrl: "https://www.starlynncare.com/california/oakland/example-home-1",
  inspectionCount: 3,
  deficiencyCount: 0,
  countsCoverThreeYears: true,
  lastInspectionDate: "2026-05-01",
  lastInspectionType: "Annual",
  lastInspectionIsComplaint: false,
  seriousFindings: [],
  memoryCareLabel: "memory care",
  licenseNumber: "1",
  licenseUrl: null,
  regulatorName: "the California Department of Social Services",
  regulatorAbbr: "CDSS",
};
const asked = (input: FacilityFaqInput) =>
  buildFacilityFaqPairs(input).some((pair) => /Assisted Living Waiver/.test(pair.q));
assert.equal(asked({ ...base, caAlwListedAsOf: "2026-03-03" }), true, "a listed home's FAQ asks it");
assert.equal(asked({ ...base, caAlwListedAsOf: null }), false);

// The hero shows the badge from the same helper, and the loader selects the column.
const hero = readFileSync("src/components/facility/profile/FacilityHero.tsx", "utf8");
assert.match(hero, /caAlwListed\(facility\.state_code, facility\.ca_alw_listed_as_of\)/);
assert.match(hero, /href=\{CA_ALW_SOURCE_URL\}/);
const loader = readFileSync("src/lib/facility/loadFacilityProfile.ts", "utf8");
assert.match(loader, /or_accepts_medicaid, ca_alw_listed_as_of,/);
assert.match(loader, /caAlwListedAsOf: facility\.ca_alw_listed_as_of/);

// Lists of waiver homes (Medi-Cal page and hubs). Families searching "medi-cal
// assisted living facilities" want names. Every list must say what the waiver
// does not pay and that openings are limited, and must never guess a county.
assert.match(CA_ALW_PAYS_NOTE, /not room and board/);
assert.match(CA_ALW_PAYS_NOTE, /openings are limited/);

const row = (name: string, citySlug: string, listed: string | null = "2026-03-03") => ({
  id: name,
  name,
  city: null,
  slug: name.toLowerCase().replace(/ /g, "-"),
  city_slug: citySlug,
  ca_alw_listed_as_of: listed,
});
const hubRows = [
  ...Array.from({ length: 12 }, (_, i) => row(`Home ${String.fromCharCode(76 - i)}`, "anaheim")),
  row("Unlisted Home", "anaheim", null),
];
const hub = caAlwHubHomes("CA", hubRows);
assert.equal(hub.count, 12, "the hub counts every listed home, not just the ones shown");
assert.equal(hub.shown.length, CA_ALW_HUB_LIMIT, "a hub shows at most 10");
assert.equal(hub.shown[0].name, "Home A", "A to Z");
assert.ok(!hub.shown.some((h) => h.name === "Unlisted Home"), "an unmatched home is never listed");
assert.equal(hub.listedAsOf, "2026-03-03");
assert.equal(caAlwHubHomes("OR", hubRows).count, 0, "no waiver list outside California");

const grouped = groupCaAlwHomes([
  row("Zeta", "anaheim"),
  row("Alpha", "fullerton"),
  row("Bay Home", "san-francisco"),
  row("Nowhere Home", "not-a-mapped-city"),
] as CaAlwHome[]);
assert.equal(grouped.total, 4);
assert.deepEqual(
  grouped.groups.map((g) => [g.name, g.homes.map((h) => h.name)]),
  [
    ["Orange County", ["Alpha", "Zeta"]],
    ["San Francisco", ["Bay Home"]],
    [CA_ALW_OTHER_GROUP, ["Nowhere Home"]],
  ],
  "grouped by county hub, a city hub where no county exists, and never a guessed county",
);
assert.equal(grouped.groups[0].hubHref, "/california/orange-county");
assert.equal(grouped.groups[2].hubHref, null);

// Lists show the same name as the profile (facilityDisplayName), never the raw
// license string: 107 of the 522 homes differed only in formatting ("Llc",
// "Iii", "..., the"), and a sourced marketing name must win on lists too.
assert.equal(caAlwHomeDisplayName(row("Ivy Cottages Iii", "anaheim") as CaAlwHome), "Ivy Cottages III");
assert.equal(
  caAlwHomeDisplayName({ ...(row("Legal Name Llc", "anaheim") as CaAlwHome), marketing_name: "Sunny Oaks" }),
  "Sunny Oaks",
);
const sortedByDisplay = groupCaAlwHomes([
  row("Oars at Greenback Lane, the", "anaheim"),
  row("Pacific Breeze", "anaheim"),
] as CaAlwHome[]).groups[0].homes.map(caAlwHomeDisplayName);
assert.deepEqual(sortedByDisplay, ["Pacific Breeze", "The Oars at Greenback Lane"], "A to Z by the name shown");
assert.match(readFileSync("src/app/library/medi-cal-and-memory-care/page.tsx", "utf8"), /\{caAlwHomeDisplayName\(home\)\}/);
assert.match(readFileSync("src/app/[state]/[city]/page.tsx", "utf8"), /\{hubDisplayName\(f\)\}/);

// The Medi-Cal page reads only published, matched homes; hubs read the same column.
const loaderAlw = readFileSync("src/lib/facility/loadCaAlwHomes.ts", "utf8");
assert.match(loaderAlw, /\.eq\("publishable", true\)/);
assert.match(loaderAlw, /\.not\("ca_alw_listed_as_of", "is", null\)/);
const medi = readFileSync("src/app/library/medi-cal-and-memory-care/page.tsx", "utf8");
assert.match(medi, /id="waiver-homes"/);
assert.match(medi, /<DataFootnote\s+source=\{`DHCS Assisted Living Waiver participating facilities, list dated \$\{alwOn\}/);
assert.doesNotMatch(medi, /does not yet mark individual/, "stale copy removed");
const hubPage = readFileSync("src/app/[state]/[city]/page.tsx", "utf8");
assert.match(hubPage, /caAlwHubHomes\(region\.state\.code, source\.facilitiesPageOrder, hubDisplayName\)/);
assert.match(hubPage, /href=\{CA_ALW_LIST_HREF\}/);
assert.match(readFileSync("src/lib/city-hub/loadCityHubSource.ts", "utf8"), /ca_alw_listed_as_of, secure_beds/);

console.log("test_ca_alw: ok");
