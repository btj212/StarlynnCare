import assert from "node:assert/strict";
import { formatFacilityName } from "../src/lib/facility/displayName.ts";
import { dedupeHomesByDisplayName } from "../src/lib/city-hub/dedupe.ts";
import {
  belongsOnCityPage,
  displayMunicipality,
} from "../src/lib/city-hub/municipality.ts";
import {
  cityHubTitle,
  cityHubH1,
  cityHubLede,
  cityHubMetaDescription,
  cityHubMetaWithCitation,
  cityDirectAnswer,
  cityGlanceStats,
  cityFaqExtras,
  memoryCareCountClause,
  EXCLUDED_HOMES_FOOTNOTE,
} from "../src/lib/city-hub/copy.ts";
import {
  CITY_HUB_SECTION_ORDER,
  SMALL_HOMES_PREVIEW_COUNT,
  careSettingCopy,
  cityHubCardGroup,
  cityHubSectionId,
  listCareChip,
  listedInMemoryCareGroup,
  peerSetPhrase,
} from "../src/lib/city-hub/careSetting.ts";
import { quoteHomesOnPage } from "../src/lib/city-hub/dedupe.ts";
import { homesForCityIndex } from "../src/lib/facility/hubPreview.ts";
import { cityHubPageExists, facilityListedOnHub } from "../src/lib/seo/indexability.ts";
import { eligibleUnderNewGate, type GateHome } from "../src/lib/facility/peerCohort.ts";
import { listingBucket } from "../src/lib/facility/productionAllowList.ts";
import { azDirectedCareLicense } from "../src/lib/facility/azDirectedCare.ts";
import { facilityPageNoun } from "../src/lib/facility/pageCopy.ts";
import { memoryCareBasis } from "../src/lib/facility/memoryCareBasis.ts";
import type { CityHubGlance } from "../src/lib/city-hub/stats.ts";
import { findingsCopy } from "../src/lib/city-hub/findings.ts";
import { hasReliable12MonthWindow } from "../src/lib/city-hub/findings.ts";
import { listLicenseLabel, listSectionDeck } from "../src/lib/city-hub/licenseLabel.ts";
import { isSeriousCityFinding } from "../src/lib/city-hub/stats.ts";
import { buildCityFaqs } from "../src/lib/content/cityFaqs.ts";
import { cityIntroForRegion, cityIntroTexts, countyIntroTexts } from "../src/lib/content/cityIntros.ts";
import { formatCostRange } from "../src/lib/content/stateCostBands.ts";
import { paFormatSeverityTag } from "../src/lib/states/PA/profileConfig.ts";
import type { Region } from "../src/lib/regions.ts";
import type { Deficiency } from "../src/lib/types.ts";

assert.equal(formatFacilityName("CLASS ACT GLENCOVE MESA, LLC"), "Class Act Glencove Mesa, LLC");
assert.equal(formatFacilityName("SUNRISE OF MESA II"), "Sunrise of Mesa II");
assert.equal(formatFacilityName("THE CITADEL ASSISTED LIVING FACILITY"), "The Citadel Assisted Living Facility");
assert.equal(formatFacilityName("PEACEFUL HAVEN ASSISTED LIVING L L C"), "Peaceful Haven Assisted Living LLC");
assert.equal(formatFacilityName("Legacy Retirement Residence"), "Legacy Retirement Residence");
assert.equal(formatFacilityName("GARDENS AT BARRY ROAD, THE"), "The Gardens at Barry Road");
assert.equal(formatFacilityName("Madison Senior Living the"), "The Madison Senior Living");
assert.equal(formatFacilityName("Casa de las Campanas"), "Casa de las Campanas");

const dupes = dedupeHomesByDisplayName([
  { id: "a", name: "Canterbury Place", inspections: 2, total_citations: 1, zip: "15201" },
  { id: "b", name: "CANTERBURY PLACE", inspections: 8, total_citations: 4, zip: "15201" },
  { id: "c", name: "Sunrise of Mesa", inspections: 1, total_citations: 0, zip: "85201" },
  { id: "d", name: "Sunrise of Mesa", inspections: 1, total_citations: 0, zip: "85202" },
]);
assert.equal(dupes.length, 3);
assert.equal(dupes.find((h) => h.zip === "15201")?.id, "b");

assert.deepEqual(
  displayMunicipality({
    stateCode: "PA",
    zip: "15228",
    name: "The Pines of Mt. Lebanon",
    citySlug: "pittsburgh",
  }),
  { slug: "mt-lebanon", name: "Mt. Lebanon" },
);
assert.equal(
  belongsOnCityPage(
    {
      stateCode: "PA",
      zip: "15234",
      name: "Discovery Commons Bethel Park",
      citySlug: "pittsburgh",
    },
    "pittsburgh",
  ),
  false,
);
assert.equal(
  belongsOnCityPage(
    {
      stateCode: "PA",
      zip: "15234",
      name: "Discovery Commons Bethel Park",
      citySlug: "pittsburgh",
    },
    "bethel-park",
  ),
  true,
);

assert.equal(
  belongsOnCityPage(
    {
      stateCode: "WA",
      zip: "99218",
      name: "Fairwood Northridge",
      citySlug: "fairwood",
      county: "Spokane",
      historicalCitySlugs: ["spokane"],
    },
    "fairwood",
  ),
  false,
);
assert.equal(
  belongsOnCityPage(
    {
      stateCode: "WA",
      zip: "99218",
      name: "Fairwood Northridge",
      citySlug: "fairwood",
      county: "Spokane",
      historicalCitySlugs: ["spokane"],
    },
    "spokane",
  ),
  true,
);
assert.equal(
  belongsOnCityPage(
    {
      stateCode: "WA",
      zip: "98058",
      name: "Fairwood King Home",
      citySlug: "fairwood",
      county: "King",
    },
    "fairwood",
  ),
  true,
);

const mesa = {
  slug: "mesa",
  name: "Mesa",
  kind: "city",
  citySlugs: ["mesa"],
  state: { code: "AZ", slug: "arizona", name: "Arizona" },
} as Region;

const title = cityHubTitle(mesa, 145);
assert.match(title, /145/);
assert.doesNotMatch(title, /169/);
assert.ok(title.length <= 60, title);
assert.match(cityHubH1(mesa, 145), /145/);
assert.match(cityHubH1(mesa, 145), /Licensed homes/);
assert.doesNotMatch(cityHubH1(mesa, 145), /Directed Care/);
const meta = cityHubMetaDescription({
  region: mesa,
  listedCount: 145,
  withCitation: 136,
  homesWithSeriousLast12: 7,
  regulatorAbbr: "ADHS",
});
assert.match(meta, /145/);
assert.match(meta, /licensed homes/);
assert.doesNotMatch(meta, /Directed Care/);
assert.doesNotMatch(meta, /licensed memory care/);

const paAbuse = paFormatSeverityTag({
  code: "55 Pa Code § 2600.42b",
  severity: 4,
  immediate_jeopardy: true,
  state_severity_raw: "Immediate Jeopardy",
} as Deficiency);
assert.equal(paAbuse?.label, "Substantiated Abuse");

const cmsIj = paFormatSeverityTag({
  code: "F0919",
  severity: 4,
  immediate_jeopardy: true,
  state_severity_raw: "Immediate Jeopardy",
} as Deficiency);
assert.equal(cmsIj?.label, "Immediate Jeopardy (CMS)");

function city(code: string, slug: string, name: string, stateSlug: string, stateName: string): Region {
  return {
    slug,
    name,
    kind: "city",
    citySlugs: [slug],
    state: { code, slug: stateSlug, name: stateName },
  } as Region;
}

const sanDiego = city("CA", "san-diego", "San Diego", "california", "California");
// Omitting memoryCareCount used to hide the undercount, because it defaulted
// to the listed count. The title still has to lead with that listed count.
assert.equal(cityHubTitle(sanDiego, 23), "San Diego, CA: Inspection Records for 23 Licensed Homes");
assert.equal(
  cityHubH1(sanDiego, 23),
  "Licensed homes in San Diego, CA: state inspection records for 23 homes",
);

const stPaul = city("MN", "st-paul", "St. Paul", "minnesota", "Minnesota");
// The dementia-license tally is 18. The title leads with the 20 listed homes.
assert.equal(
  cityHubTitle(stPaul, 20, { dementiaLicenseCount: 18 }),
  "St. Paul, MN: Inspection Records for 20 Licensed Homes",
);
assert.doesNotMatch(cityHubTitle(stPaul, 20, { dementiaLicenseCount: 18 }), /\b18\b/);
assert.equal(
  cityHubH1(stPaul, 20, 18),
  "Licensed homes in St. Paul, MN: state inspection records for 20 homes",
);
assert.doesNotMatch(cityHubH1(stPaul, 20, 18), /\b18\b/);
assert.match(
  cityHubMetaDescription({
    region: stPaul,
    listedCount: 20,
    withCitation: 7,
    regulatorAbbr: "MDH",
  }),
  /Compare 20/,
);
assert.doesNotMatch(
  cityHubMetaDescription({
    region: stPaul,
    listedCount: 20,
    withCitation: 7,
    regulatorAbbr: "MDH",
  }),
  /no finding|clean record/i,
);

const kc = city("MO", "kansas-city", "Kansas City", "missouri", "Missouri");
assert.equal(cityHubTitle(kc, 19), "Kansas City, MO: Inspection Records for 19 Licensed Homes");
const kcFaqs = buildCityFaqs(kc, { totalCount: 19, facilitiesWithDeficiency: 18 });
assert.ok(kcFaqs.every((p) => !/Medi-Cal|CDSS|RCFE|Type-A or Type-B deficiency from CDSS/i.test(p.q + p.a)));
assert.ok(kcFaqs.some((p) => /MO HealthNet/i.test(p.q)));
assert.equal(findingsCopy("MO").source.includes("DHSS"), true);
assert.equal(findingsCopy("MN").source.includes("144G"), true);
assert.equal(findingsCopy("OR").source.includes("Oregon DHS"), true);
assert.doesNotMatch(findingsCopy("MN").findingPhrase, /Type-A|Type-B|CDSS/);
assert.doesNotMatch(findingsCopy("OR").findingPhrase, /Type-A|Type-B|CDSS/);
assert.doesNotMatch(findingsCopy("MO").findingPhrase, /Type-A|Type-B|CDSS/);
assert.equal(isSeriousCityFinding({ class: null, severity: 4 }, "OR"), false);
assert.equal(isSeriousCityFinding({ class: "I", severity: 2 }, "MO"), true);
assert.equal(isSeriousCityFinding({ class: "III", severity: 4 }, "MO"), false);
assert.equal(hasReliable12MonthWindow(5), false);
assert.equal(hasReliable12MonthWindow(8), true);

const portland = city("OR", "portland", "Portland", "oregon", "Oregon");
assert.equal(cityHubTitle(portland, 17), "Portland, OR: Inspection Records for 17 Licensed Homes");
assert.equal(
  listLicenseLabel({
    stateCode: "OR",
    care_category: "alf_memory_care",
    license_type: "RCF",
  }),
  "RCF",
);
assert.equal(
  listLicenseLabel({
    stateCode: "MO",
    care_category: "alf_general",
    mo_level_of_care: "ALF",
  }),
  "ALF",
);
assert.match(
  listLicenseLabel({
    stateCode: "MN",
    care_category: "alf_memory_care",
    mn_dementia_care_licensed: false,
  }),
  /no dementia care license/i,
);
assert.doesNotMatch(listSectionDeck("minnesota", "medium"), /RCFE/);
assert.doesNotMatch(listSectionDeck("oregon", "medium"), /RCFE/);
assert.doesNotMatch(listSectionDeck("missouri", "medium"), /RCFE/);
assert.match(listSectionDeck("california", "medium"), /RCFE/);

const afhBasisNone = memoryCareBasis({
  state_code: "WA",
  wa_facility_type: "AFH",
  wa_dementia_specialty: true,
  serves_memory_care: true,
});
assert.equal(
  listCareChip({ stateCode: "WA", basis: afhBasisNone }),
  "Dementia credential",
);
assert.equal(
  listCareChip({
    stateCode: "WA",
    basis: memoryCareBasis({
      state_code: "WA",
      wa_facility_type: "ALF",
      mc_designation_type: "accepts_dementia_no_secured_unit",
      mc_program_quote: "We do have dementia residents.",
    }),
  }),
  "Confirmed: accepts residents with dementia",
);
assert.equal(
  cityHubCardGroup({
    careChip: "Confirmed: accepts residents with dementia",
    capacityTier: "medium",
    inMemoryCareGroup: false,
  }),
  "confirmed-accepts",
);
const mccBasis = memoryCareBasis({
  state_code: "WA",
  wa_facility_type: "ALF",
  wa_memory_care_certified: true,
  wa_dementia_specialty: true,
});
assert.equal(listCareChip({ stateCode: "WA", basis: mccBasis }), "Memory Care Certified");
const sdcBasis = memoryCareBasis({
  state_code: "WA",
  wa_facility_type: "ALF",
  wa_earc_sdc_contracted: true,
});
assert.equal(
  listCareChip({ stateCode: "WA", basis: sdcBasis }),
  "Specialized Dementia Care contract",
);
const operatorBasis = memoryCareBasis({
  state_code: "WA",
  wa_facility_type: "AFH",
  mc_program_confirmed: true,
  mc_program_source_url: "https://example.com/home",
});
assert.equal(
  listCareChip({ stateCode: "WA", basis: operatorBasis }),
  "Memory care program (operator)",
);

assert.equal(
  listedInMemoryCareGroup({
    stateSlug: "washington",
    careChip: null,
    servesMemoryCare: true,
    memoryCareDisclosureFiled: false,
  }),
  false,
);
assert.equal(
  listedInMemoryCareGroup({
    stateSlug: "washington",
    careChip: "Memory Care Certified",
    servesMemoryCare: true,
    memoryCareDisclosureFiled: false,
  }),
  true,
);
assert.equal(
  listedInMemoryCareGroup({
    stateSlug: "washington",
    careChip: "Dementia credential",
    servesMemoryCare: true,
    memoryCareDisclosureFiled: false,
  }),
  false,
);
assert.equal(
  cityHubCardGroup({
    careChip: "Memory Care Certified",
    capacityTier: "large",
    inMemoryCareGroup: true,
  }),
  "memory-care",
);
assert.equal(
  cityHubCardGroup({
    careChip: "Dementia credential",
    capacityTier: "small",
    inMemoryCareGroup: false,
  }),
  "credential",
);
assert.equal(
  cityHubCardGroup({
    careChip: null,
    capacityTier: "medium",
    inMemoryCareGroup: false,
  }),
  "other",
);

const vancouverFaqs = cityFaqExtras({
  region: city("WA", "vancouver", "Vancouver", "washington", "Washington"),
  glance: {
    listedCount: 12,
    sdcCount: 3,
    size: { lte6: 8, from7to10: 1, gte11: 3 },
  } as CityHubGlance,
});
const certifiedAnswer =
  vancouverFaqs.find((pair) => pair.q.startsWith("What does Memory Care Certified"))?.a ?? "";
assert.doesNotMatch(certifiedAnswer, /adult family home dementia specialty/);
assert.match(certifiedAnswer, /don't count it as memory care/);
assert.match(certifiedAnswer, /Confirmed: accepts residents with dementia/);
assert.match(certifiedAnswer, /Dementia credential/);
assert.match(certifiedAnswer, /does not confirm the home currently accepts/);
assert.match(certifiedAnswer, /Neither label is a secured or dedicated unit/);

type HubHome = {
  id: string;
  name: string;
  beds: number | null;
  inspections: number;
  total_citations: number;
  capacity_tier: "small" | "medium" | "large" | "unknown";
  careChip: string | null;
  serves_memory_care: boolean;
  memory_care_disclosure_filed: boolean;
};

function sectionFor(home: HubHome, stateSlug: string) {
  return cityHubSectionId({
    careChip: home.careChip,
    capacityTier: home.capacity_tier,
    inMemoryCareGroup: listedInMemoryCareGroup({
      stateSlug,
      careChip: home.careChip,
      servesMemoryCare: home.serves_memory_care,
      memoryCareDisclosureFiled: home.memory_care_disclosure_filed,
    }),
  });
}

function listedSections(homes: HubHome[], stateCode: string, stateSlug: string) {
  const listed = homesForCityIndex(homes, stateCode);
  const sections = new Map<string, string>();
  for (const home of listed) sections.set(home.id, sectionFor(home, stateSlug));
  return { listed, sections };
}

// Mesa-like: the old rule hid the 8-bed home with no citations and the 6-bed
// home with no citations. The page now lists every one, once, and the number
// it prints is that list.
const mesaLike: HubHome[] = [
  {
    id: "large",
    name: "Large Home",
    beds: 80,
    inspections: 4,
    total_citations: 2,
    capacity_tier: "large",
    careChip: "Directed Care",
    serves_memory_care: true,
    memory_care_disclosure_filed: false,
  },
  {
    id: "medium-uncited",
    name: "Eight Bed Home",
    beds: 8,
    inspections: 1,
    total_citations: 0,
    capacity_tier: "medium",
    careChip: null,
    serves_memory_care: false,
    memory_care_disclosure_filed: false,
  },
  {
    id: "small-uncited",
    name: "Six Bed Home",
    beds: 6,
    inspections: 1,
    total_citations: 0,
    capacity_tier: "small",
    careChip: null,
    serves_memory_care: false,
    memory_care_disclosure_filed: false,
  },
  {
    id: "small-cited",
    name: "Cited Cottage",
    beds: 5,
    inspections: 2,
    total_citations: 1,
    capacity_tier: "small",
    careChip: null,
    serves_memory_care: false,
    memory_care_disclosure_filed: false,
  },
  {
    id: "other",
    name: "Other Licensed",
    beds: 40,
    inspections: 3,
    total_citations: 1,
    capacity_tier: "medium",
    careChip: null,
    serves_memory_care: false,
    memory_care_disclosure_filed: false,
  },
];
const mesaListed = listedSections(mesaLike, "AZ", "arizona");
assert.equal(mesaListed.listed.length, mesaLike.length, "small and uncited homes stay on the list");
assert.equal(mesaListed.sections.size, mesaLike.length, "each home is in exactly one section");
assert.equal(mesaListed.sections.get("large"), "memory-care-large");
assert.equal(mesaListed.sections.get("medium-uncited"), "other");
assert.equal(mesaListed.sections.get("small-uncited"), "small");
assert.equal(mesaListed.sections.get("small-cited"), "small");
assert.equal(mesaListed.sections.get("other"), "other");

// Personal Care stays out of the memory-care section even when
// serves_memory_care is still true. Directed Care stays in. California
// still groups on that flag.
assert.equal(
  listedInMemoryCareGroup({
    stateSlug: "arizona",
    careChip: null,
    servesMemoryCare: true,
    memoryCareDisclosureFiled: false,
    azLicenseLevel: "Personal Care",
  }),
  false,
);
assert.equal(
  listedInMemoryCareGroup({
    stateSlug: "arizona",
    careChip: "Directed Care",
    servesMemoryCare: true,
    memoryCareDisclosureFiled: true,
    azLicenseLevel: "Directed Care",
  }),
  true,
);
assert.equal(
  listedInMemoryCareGroup({
    stateSlug: "california",
    servesMemoryCare: true,
    memoryCareDisclosureFiled: false,
  }),
  true,
);
assert.equal(
  listCareChip({
    stateCode: "AZ",
    basis: memoryCareBasis({
      state_code: "AZ",
      az_license_level: "Personal Care",
      license_type: "Assisted Living Home",
      serves_memory_care: true,
    }),
  }),
  null,
);
assert.equal(
  listCareChip({
    stateCode: "AZ",
    basis: memoryCareBasis({
      state_code: "AZ",
      az_license_level: "Directed Care",
      license_type: "Assisted Living Home",
    }),
  }),
  "Directed Care",
);
assert.equal(
  facilityListedOnHub({ stateCode: "AZ", beds: 8, deficiencyCount: 0, inspectionCount: 1 }),
  true,
);
assert.equal(
  facilityListedOnHub({ stateCode: "WA", beds: 6, deficiencyCount: 0, inspectionCount: 0 }),
  true,
);

const shown = mesaListed.listed.length;
const listedOnPage = [...mesaListed.sections.values()].length;
assert.equal(shown, listedOnPage, "the number on the page is the number of homes listed");

// Washington: a confirmed home and a credential home stay in those sections
// even at 6 beds. A small home with no tier chip is a small home. None of
// them is dropped, and none is listed twice.
const washington: HubHome[] = [
  {
    id: "wa-confirmed",
    name: "Amber Hills",
    beds: 6,
    inspections: 0,
    total_citations: 0,
    capacity_tier: "small",
    careChip: "Confirmed: accepts residents with dementia",
    serves_memory_care: false,
    memory_care_disclosure_filed: false,
  },
  {
    id: "wa-credential",
    name: "Specialty Family Home",
    beds: 6,
    inspections: 0,
    total_citations: 0,
    capacity_tier: "small",
    careChip: "Dementia credential",
    serves_memory_care: false,
    memory_care_disclosure_filed: false,
  },
  {
    id: "wa-small",
    name: "Plain Family Home",
    beds: 6,
    inspections: 0,
    total_citations: 0,
    capacity_tier: "small",
    careChip: null,
    serves_memory_care: false,
    memory_care_disclosure_filed: false,
  },
  {
    id: "wa-memory",
    name: "Certified House",
    beds: 60,
    inspections: 3,
    total_citations: 1,
    capacity_tier: "large",
    careChip: "Memory Care Certified",
    serves_memory_care: true,
    memory_care_disclosure_filed: false,
  },
];
const wa = listedSections(washington, "WA", "washington");
assert.equal(wa.listed.length, washington.length);
assert.equal(wa.sections.size, washington.length);
assert.equal(wa.sections.get("wa-confirmed"), "confirmed-accepts");
assert.equal(wa.sections.get("wa-credential"), "credential");
assert.equal(wa.sections.get("wa-small"), "small");
assert.equal(wa.sections.get("wa-memory"), "memory-care-large");
assert.ok(
  CITY_HUB_SECTION_ORDER.indexOf("confirmed-accepts") <
    CITY_HUB_SECTION_ORDER.indexOf("credential"),
);
assert.ok(
  CITY_HUB_SECTION_ORDER.indexOf("credential") < CITY_HUB_SECTION_ORDER.indexOf("small"),
);
assert.ok(CITY_HUB_SECTION_ORDER.indexOf("small") < CITY_HUB_SECTION_ORDER.indexOf("other"));
assert.equal(SMALL_HOMES_PREVIEW_COUNT, 24);

const manySmall = Array.from({ length: 30 }, (_, i) => i);
assert.equal(manySmall.slice(0, SMALL_HOMES_PREVIEW_COUNT).length, 24);
assert.equal(manySmall.length, 30);

// A city with nothing to list is not a hub, so it is not counted or linked.
const hubCities = [
  { slug: "mesa", listedCount: 169 },
  { slug: "empty", listedCount: 0 },
].filter((city) => cityHubPageExists(city.listedCount));
assert.deepEqual(hubCities.map((city) => city.slug), ["mesa"]);
assert.equal(cityHubPageExists(0), false);
assert.equal(cityHubPageExists(1), true);

// Same name and ZIP in Pennsylvania is one line. The headline uses that count.
const pittsburgh = quoteHomesOnPage(
  [
    { id: "a", name: "Canterbury Place", inspections: 1, total_citations: 0, zip: "15201" },
    { id: "b", name: "CANTERBURY PLACE", inspections: 4, total_citations: 2, zip: "15201" },
    { id: "c", name: "Other Home", inspections: 1, total_citations: 0, zip: "15201" },
  ],
  "PA",
);
assert.equal(pittsburgh.length, 2);
assert.equal(quoteHomesOnPage(pittsburgh, "AZ").length, 2);

// The title, meta, and lede have to count every listed home. A memory-care
// count is only a clause. These fixtures are the cities where the list and
// the memory-care subset diverged.
const oakland = city("CA", "oakland", "Oakland", "california", "California");
const oaklandParenthetical = "Oakland, CA: Inspection Records for 26 Homes (10 Memory Care)";
// One character over the 60-character title limit, so the Licensed Homes form is used.
assert.equal(oaklandParenthetical.length, 61);
const oaklandTitle = cityHubTitle(oakland, 26, { memoryCareCount: 10 });
assert.equal(oaklandTitle, "Oakland, CA: Inspection Records for 26 Licensed Homes");
assert.ok(oaklandTitle.length <= 60, oaklandTitle);
assert.match(oaklandTitle, /^Oakland, CA: Inspection Records for 26/);
assert.doesNotMatch(oaklandTitle, /\b10\b/);
// The same pattern is kept when it is exactly 60 characters.
assert.equal("Oakland, CA: Inspection Records for 26 Homes (8 Memory Care)".length, 60);
assert.equal(
  cityHubTitle(oakland, 26, { memoryCareCount: 8 }),
  "Oakland, CA: Inspection Records for 26 Homes (8 Memory Care)",
);
const oaklandMeta = cityHubMetaDescription({
  region: oakland,
  listedCount: 26,
  withCitation: 8,
  regulatorAbbr: "CDSS",
  memoryCareCount: 10,
});
assert.match(oaklandMeta, /^26\b/);
assert.match(oaklandMeta, /including 10 with memory care/);
const oaklandLede = cityHubLede(26, 10, "CDSS", "CA");
assert.match(oaklandLede, /^26 licensed homes, including 10 with memory care on record\./);
assert.match(oaklandLede, /Every citation comes from CDSS primary data\.$/);
assert.doesNotMatch(oaklandLede, /referral|commission|paid placement/i);

// Large lists do not fit the parenthetical, so the title still leads with n.
const sanDiegoListed = cityHubTitle(sanDiego, 164, { memoryCareCount: 23 });
assert.equal(sanDiegoListed, "San Diego, CA: Inspection Records for 164 Licensed Homes");
assert.ok(sanDiegoListed.length <= 60, sanDiegoListed);
assert.match(cityHubLede(164, 23, "CDSS", "CA"), /^164 licensed homes, including 23 with memory care on record\./);
const portlandListed = cityHubTitle(portland, 334, { memoryCareCount: 17 });
assert.equal(portlandListed, "Portland, OR: Inspection Records for 334 Licensed Homes");
assert.ok(portlandListed.length <= 60, portlandListed);
assert.match(cityHubLede(334, 17, "OR DHS", "OR"), /^334 licensed homes, including 17 with memory care on record\./);
assert.match(
  cityHubMetaDescription({
    region: portland,
    listedCount: 334,
    withCitation: 17,
    regulatorAbbr: "OR DHS",
    memoryCareCount: 17,
  }),
  /^334\b/,
);
assert.match(
  cityHubMetaDescription({
    region: portland,
    listedCount: 334,
    withCitation: 17,
    regulatorAbbr: "OR DHS",
    memoryCareCount: 17,
  }),
  /including 17 with memory care/,
);

// A long California name skips the Licensed Homes form and uses the older
// shorter fallback, still within 60 characters and still counting listed homes.
const rancho = city(
  "CA",
  "rancho-santa-margarita",
  "Rancho Santa Margarita",
  "california",
  "California",
);
const ranchoTitle = cityHubTitle(rancho, 12, { memoryCareCount: 3 });
assert.equal(ranchoTitle, "Rancho Santa Margarita, CA: 12 Homes — Inspection Records");
assert.ok(ranchoTitle.length <= 60, ranchoTitle);
assert.match(ranchoTitle, /\b12\b/);
assert.doesNotMatch(ranchoTitle, /Memory Care|Licensed Homes/);
const longCa = cityHubTitle(
  city("CA", "long", "Rancho Santa Margarita Foothills", "california", "California"),
  4,
  { memoryCareCount: 1 },
);
assert.ok(longCa.length <= 60, longCa);
assert.match(longCa, /\b4\b/);

// No memory-care clause when none of the listed homes are memory care.
const fresno = city("CA", "fresno", "Fresno", "california", "California");
assert.equal(
  cityHubTitle(fresno, 8, { memoryCareCount: 0 }),
  "Fresno, CA: Inspection Records for 8 Licensed Homes",
);
assert.doesNotMatch(cityHubTitle(fresno, 8, { memoryCareCount: 0 }), /[Mm]emory [Cc]are/);
const fresnoMeta = cityHubMetaDescription({
  region: fresno,
  listedCount: 8,
  withCitation: 3,
  regulatorAbbr: "CDSS",
  memoryCareCount: 0,
});
assert.match(fresnoMeta, /\b8\b/);
assert.doesNotMatch(fresnoMeta, /memory care|including/i);
assert.equal(
  cityHubLede(8, 0, "CDSS"),
  "8 licensed homes. Every citation comes from CDSS primary data.",
);

// A mixed list is not named as if every home were memory care.
assert.equal(careSettingCopy("CA").hubNoun, "licensed homes");
assert.equal(careSettingCopy("OR").hubNoun, "licensed homes");
assert.equal(careSettingCopy("MO").hubNoun, "licensed homes");
assert.equal(careSettingCopy("IL").hubNoun, "licensed homes");
assert.equal(careSettingCopy("CA").memoryCareNoun, "licensed memory care facilities");
assert.equal(careSettingCopy("OR").memoryCareNoun, "memory care endorsed homes");
assert.equal(
  careSettingCopy("MO").memoryCareNoun,
  "DHSS-licensed assisted living and residential care homes",
);
assert.equal(careSettingCopy("AZ").hubNoun, "licensed homes");
assert.equal(careSettingCopy("AZ").memoryCareNoun, "Directed Care homes");
assert.equal(careSettingCopy("AZ").h1Topic, "Licensed homes");
assert.equal(careSettingCopy("WA").hubNoun, "licensed homes");
assert.equal(careSettingCopy("PA").hubNoun, "licensed homes");
assert.equal(careSettingCopy("TX").hubNoun, "licensed homes");
assert.equal(careSettingCopy("CO").hubNoun, "licensed homes");
assert.equal(careSettingCopy("CO").memoryCareNoun, "memory care facilities");
assert.equal(careSettingCopy("CO").facilityNoun, "licensed home");
assert.equal(careSettingCopy("CO").h1Topic, "Licensed homes");
const denver = city("CO", "denver", "Denver", "colorado", "Colorado");
assert.equal(careSettingCopy("CO").collectionName("Denver"), "Licensed homes in Denver");
assert.equal(
  cityHubH1(denver, 40, 6),
  "Licensed homes in Denver, CO: state inspection records for 40 homes",
);
assert.doesNotMatch(cityHubH1(denver, 40, 6), /Memory care|\b6\b/);
assert.equal(
  cityHubH1(oakland, 26, 10),
  "Licensed homes in Oakland, CA: state inspection records for 26 homes",
);
assert.doesNotMatch(cityHubH1(oakland, 26, 10), /\b10\b/);
assert.equal(
  cityHubH1(portland, 334, 17),
  "Licensed homes in Portland, OR: state inspection records for 334 homes",
);
assert.doesNotMatch(cityHubH1(portland, 334, 17), /\b17\b/);
assert.equal(
  EXCLUDED_HOMES_FOOTNOTE,
  "Licensed homes left off this list under the listing rules. An inspection may be missing from the records we hold. Some Arizona homes of 10 beds or fewer stay off this list under the listing rules.",
);
assert.doesNotMatch(
  EXCLUDED_HOMES_FOOTNOTE,
  /(?<!Some )Arizona homes of 10 beds or fewer stay off/,
);
for (const sample of [
  { region: oakland, n: 26, mc: 10 },
  { region: portland, n: 334, mc: 17 },
  { region: kc, n: 19, mc: 7 },
  { region: city("IL", "chicago", "Chicago", "illinois", "Illinois"), n: 40, mc: 9 },
]) {
  assert.ok(sample.n > sample.mc);
  const blob = [
    cityHubTitle(sample.region, sample.n, { memoryCareCount: sample.mc }),
    cityHubMetaDescription({
      region: sample.region,
      listedCount: sample.n,
      withCitation: 2,
      regulatorAbbr: "CDSS",
      memoryCareCount: sample.mc,
    }),
    cityHubLede(sample.n, sample.mc, "CDSS"),
    careSettingCopy(sample.region.state.code).hubNoun,
  ].join("\n");
  assert.doesNotMatch(blob, /licensed memory care facilities/);
}

// Texas copy must not turn an empty citation file into a clean record.
const houston = city("TX", "houston", "Houston", "texas", "Texas");
const houstonTitle = cityHubTitle(houston, 40, { memoryCareCount: 12 });
const houstonMeta = cityHubMetaDescription({
  region: houston,
  listedCount: 40,
  withCitation: 0,
  regulatorAbbr: "HHSC",
  memoryCareCount: 12,
});
const houstonLede = cityHubLede(40, 12, "HHSC", "TX");
const houstonZero = cityHubMetaDescription({
  region: houston,
  listedCount: 40,
  withCitation: 0,
  regulatorAbbr: "HHSC",
  memoryCareCount: 0,
});
const texasCopy = [houstonTitle, houstonMeta, houstonLede, houstonZero].join("\n");
assert.doesNotMatch(texasCopy, /0 citations|no citations|clean record/i);
assert.match(houstonTitle, /\b40\b/);
assert.equal(houstonMeta, "40 licensed homes in Houston. HHSC inspection records.");
assert.doesNotMatch(houstonMeta, /referral|commission|lead fee|paid placement/i);
assert.doesNotMatch(houstonMeta, /with memory care/);
assert.doesNotMatch(houstonLede, /with memory care/);
assert.doesNotMatch(houstonZero, /memory care|including/i);

// Missouri uses the shared listed-count title. The parenthetical fits Joplin.
const joplin = city("MO", "joplin", "Joplin", "missouri", "Missouri");
assert.equal(
  cityHubTitle(joplin, 8, { memoryCareCount: 3 }),
  "Joplin, MO: Inspection Records for 8 Homes (3 Memory Care)",
);
assert.match(cityHubLede(8, 3, "DHSS", "MO"), /^8 licensed homes, including 3 with memory care on record\./);

// Minnesota no longer leads with the dementia-license count.
const duluth = city("MN", "duluth", "Duluth", "minnesota", "Minnesota");
const duluthTitle = cityHubTitle(duluth, 12, { dementiaLicenseCount: 9, memoryCareCount: 4 });
assert.equal(duluthTitle, "Duluth, MN: Inspection Records for 12 Homes (4 Memory Care)");
assert.doesNotMatch(duluthTitle, /\b9\b/);
assert.match(
  cityHubMetaDescription({
    region: duluth,
    listedCount: 12,
    withCitation: 3,
    regulatorAbbr: "MDH",
    memoryCareCount: 4,
  }),
  /^Compare 12\b/,
);
assert.match(
  cityHubMetaDescription({
    region: duluth,
    listedCount: 12,
    withCitation: 3,
    regulatorAbbr: "MDH",
    memoryCareCount: 4,
  }),
  /including 4 with memory care/,
);

// Arizona, Washington, and Pennsylvania already led with the listed count.
assert.equal(
  cityHubTitle(mesa, 145, { memoryCareCount: 10 }),
  "Mesa, AZ: 145 Licensed Homes — Inspection Records",
);
assert.doesNotMatch(cityHubTitle(mesa, 145, { memoryCareCount: 10 }), /\b10\b/);
const seattle = city("WA", "seattle", "Seattle", "washington", "Washington");
assert.equal(
  cityHubTitle(seattle, 30, { memoryCareCount: 5 }),
  "Seattle, WA: 30 Homes and Their Inspection Records",
);
assert.doesNotMatch(cityHubTitle(seattle, 30, { memoryCareCount: 5 }), /5 Memory Care/);
const erie = city("PA", "erie", "Erie", "pennsylvania", "Pennsylvania");
assert.equal(
  cityHubTitle(erie, 8, { memoryCareCount: 3 }),
  "Erie, PA: 8 Homes and Their Inspection Records",
);
assert.doesNotMatch(cityHubTitle(erie, 8, { memoryCareCount: 3 }), /3 Memory Care/);
assert.doesNotMatch(cityHubTitle(erie, 8, { memoryCareCount: 3 }), /Memory Care/);
const mountPocono = city(
  "PA",
  "mount-pocono-borough",
  "Mount Pocono Borough",
  "pennsylvania",
  "Pennsylvania",
);
assert.equal(
  cityHubTitle(mountPocono, 12, { memoryCareCount: 4 }),
  "Mount Pocono Borough, PA: 12 Homes — Inspection Records",
);
const upperProvidence = city(
  "PA",
  "upper-providence-township",
  "Upper Providence Township",
  "pennsylvania",
  "Pennsylvania",
);
assert.equal(
  cityHubTitle(upperProvidence, 128, { memoryCareCount: 9 }),
  "Upper Providence Township, PA: 128 Homes",
);
for (const sample of [
  { region: erie, n: 8 },
  { region: mountPocono, n: 12 },
  { region: upperProvidence, n: 128 },
  { region: city("PA", "king-of-prussia", "King of Prussia", "pennsylvania", "Pennsylvania"), n: 40 },
]) {
  const title = cityHubTitle(sample.region, sample.n, { memoryCareCount: 3 });
  assert.doesNotMatch(title, /Memory Care/, title);
  assert.ok(title.length <= 60, title);
  assert.match(title, new RegExp(`\\b${sample.n}\\b`), title);
}

const houstonIntro = cityIntroForRegion("TX", "houston") ?? "";
assert.match(houstonIntro, /family commute time and proximity to medical centers/);
assert.match(
  houstonIntro,
  /HHSC Alzheimer Certification is shown on a home's record when the home holds one/,
);
assert.match(houstonIntro, /Compare HHSC LTCR inspection findings before touring/);
assert.doesNotMatch(houstonIntro, /\b(?:all|every)\b[\s\S]{0,80}alzheimer/i);
assert.doesNotMatch(houstonIntro, /alzheimer[\s\S]{0,80}\b(?:all|every)\b/i);

// Arizona, Washington, and Pennsylvania do not add a memory-care clause.
for (const sample of [
  { region: mesa, n: 145, mc: 10, reg: "ADHS" },
  { region: seattle, n: 30, mc: 5, reg: "DSHS" },
  { region: erie, n: 8, mc: 3, reg: "PA DHS" },
]) {
  const title = cityHubTitle(sample.region, sample.n, { memoryCareCount: sample.mc });
  const meta = cityHubMetaDescription({
    region: sample.region,
    listedCount: sample.n,
    withCitation: 2,
    regulatorAbbr: sample.reg,
    memoryCareCount: sample.mc,
  });
  const lede = cityHubLede(sample.n, sample.mc, sample.reg, sample.region.state.code);
  assert.match(title, new RegExp(`\\b${sample.n}\\b`));
  assert.match(meta, new RegExp(`\\b${sample.n}\\b`));
  assert.match(lede, new RegExp(`^${sample.n} licensed homes\\.`));
  for (const text of [title, meta, lede]) {
    assert.doesNotMatch(text, /with memory care/);
  }
}

assert.equal(
  cityHubMetaDescription({
    region: erie,
    listedCount: 8,
    withCitation: 2,
    regulatorAbbr: "PA DHS",
    memoryCareCount: 3,
  }),
  "Compare 8 licensed homes in Erie by PA DHS inspection record.",
);

// No city meta uses "independent" as a claim about the data.
for (const sample of [
  { region: mesa, n: 145, mc: 10, reg: "ADHS" },
  { region: seattle, n: 30, mc: 5, reg: "DSHS" },
  { region: erie, n: 8, mc: 3, reg: "PA DHS" },
  { region: erie, n: 8, mc: 0, reg: "PA DHS" },
  { region: houston, n: 40, mc: 12, reg: "HHSC" },
  { region: sanDiego, n: 164, mc: 23, reg: "CDSS" },
  { region: stPaul, n: 20, mc: 4, reg: "MDH" },
  { region: joplin, n: 8, mc: 3, reg: "DHSS" },
  { region: portland, n: 334, mc: 17, reg: "ODHS" },
  { region: city("CO", "denver", "Denver", "colorado", "Colorado"), n: 40, mc: 6, reg: "CDPHE" },
  { region: city("IL", "chicago", "Chicago", "illinois", "Illinois"), n: 40, mc: 9, reg: "IDPH" },
]) {
  const meta = cityHubMetaDescription({
    region: sample.region,
    listedCount: sample.n,
    withCitation: 2,
    regulatorAbbr: sample.reg,
    memoryCareCount: sample.mc,
  });
  assert.doesNotMatch(meta, /independent/i, meta);
}

// TEST FIXTURE, not a live count: 50 listed homes, 10 with memory care,
// 3 of those 10 have a citation, and 7 of all 50 have a citation.
// The printed citation number has to name the same set the sentence is about.
{
  const listedCited = 7;
  const memoryCareCited = 3;
  const azCited = cityHubMetaWithCitation("AZ", 10, listedCited, memoryCareCited);
  assert.equal(azCited, listedCited);
  const azMeta = cityHubMetaDescription({
    region: mesa,
    listedCount: 50,
    withCitation: azCited,
    regulatorAbbr: "ADHS",
    memoryCareCount: 10,
  });
  assert.match(azMeta, /50 licensed homes/);
  assert.match(azMeta, /7 have a citation on file/);
  assert.doesNotMatch(azMeta, /with memory care/);
  assert.doesNotMatch(azMeta, /\b3 have a citation/);
  const azZero = cityHubMetaDescription({
    region: mesa,
    listedCount: 50,
    withCitation: cityHubMetaWithCitation("AZ", 10, 0, memoryCareCited),
    regulatorAbbr: "ADHS",
    memoryCareCount: 10,
  });
  assert.doesNotMatch(azZero, /0 citations|no citations|\b0 have a citation/i);

  for (const region of [
    city("CO", "denver", "Denver", "colorado", "Colorado"),
    city("IL", "chicago", "Chicago", "illinois", "Illinois"),
  ]) {
    const cited = cityHubMetaWithCitation(region.state.code, 10, listedCited, memoryCareCited);
    assert.equal(cited, memoryCareCited);
    const meta = cityHubMetaDescription({
      region,
      listedCount: 50,
      withCitation: cited,
      regulatorAbbr: "REG",
      memoryCareCount: 10,
    });
    assert.match(meta, /50 licensed homes/);
    assert.match(meta, /including 10 with memory care/);
    assert.match(meta, /3 of the homes with memory care have citations on file/);
    assert.doesNotMatch(meta, /\b7 have citations on file/);
    assert.doesNotMatch(meta, /\b3 have citations on file/);
  }
}

// A zero citation count is not written as a clean record.
function zeroGlance(listedCount: number, patch: Partial<CityHubGlance> = {}): CityHubGlance {
  return {
    listedCount,
    publishableCount: listedCount,
    excludedCount: 0,
    bedsTotal: 0,
    zipCount: 0,
    withCitation: 0,
    withCitationPct: 0,
    inspectionsLast12: 8,
    citationsLast12: 0,
    citationsPrior12: 0,
    citationsLast36: 0,
    seriousLast12: 0,
    homesWithSeriousLast12: 0,
    typeALast12: 0,
    homesWithTypeALast12: 0,
    newestInspection: null,
    severityMeasured: true,
    size: { lte6: 0, from7to10: 0, gte11: 0 },
    sdcCount: 0,
    pchCount: 0,
    alrCount: 0,
    dementiaLicenseCount: 0,
    ccrcCount: 0,
    topCitedLast12Name: null,
    topCitedLast12Count: 0,
    ...patch,
  };
}

const waWithSdc = cityDirectAnswer({
  region: seattle,
  glance: zeroGlance(12, { sdcCount: 3, size: { lte6: 4, from7to10: 2, gte11: 6 } }),
  regulatorAbbr: "DSHS",
});
assert.match(waWithSdc.a, /Specialized Dementia Care contract/);
assert.match(waWithSdc.a, /3 Seattle homes on this page have one/);
const waWithoutSdc = cityDirectAnswer({
  region: seattle,
  glance: zeroGlance(12, { sdcCount: 0 }),
  regulatorAbbr: "DSHS",
});
assert.doesNotMatch(waWithoutSdc.a, /Specialized Dementia Care/);
const oaklandAnswer = cityDirectAnswer({
  region: oakland,
  glance: zeroGlance(26),
  regulatorAbbr: "CDSS",
});
assert.match(
  oaklandAnswer.a,
  /^A listed California home holds an RCFE, RCFE-CCRC, or Residential Care Elderly license, or it is a nursing home\. Memory care is a label on that home's own record\./,
);

const REASSURANCE =
  /\bno findings?\b|\bno citations?\b|\bclean record\b|\bclean\b|\bzero violations\b|\bnone on file\b|\bspotless\b|\bno deficiencies\b|\bnone has a finding\b|\bnone on listed\b|\b0 citations\b/i;

for (const sample of [
  { region: stPaul, reg: "MDH" },
  { region: mesa, reg: "ADHS" },
  { region: oakland, reg: "CDSS" },
  { region: portland, reg: "OR DHS" },
]) {
  const code = sample.region.state.code;
  const glance = zeroGlance(12, {
    severityMeasured: code !== "OR",
    dementiaLicenseCount: code === "MN" ? 4 : 0,
  });
  const answer = cityDirectAnswer({
    region: sample.region,
    glance,
    regulatorAbbr: sample.reg,
    listedPrice: null,
  });
  const stats = cityGlanceStats(sample.region, glance, "src")
    .map((item) => `${item.n} ${item.label} ${item.delta ?? ""}`)
    .join("\n");
  const extras = cityFaqExtras({ region: sample.region, glance })
    .map((pair) => `${pair.q} ${pair.a}`)
    .join("\n");
  const faqs = buildCityFaqs(sample.region, { totalCount: 12, facilitiesWithDeficiency: 0 })
    .map((pair) => `${pair.q} ${pair.a}`)
    .join("\n");
  const meta = cityHubMetaDescription({
    region: sample.region,
    listedCount: 12,
    withCitation: 0,
    homesWithSeriousLast12: 0,
    homesWithTypeALast12: 0,
    regulatorAbbr: sample.reg,
    memoryCareCount: 3,
  });
  const blob = [
    cityHubTitle(sample.region, 12, { memoryCareCount: 3 }),
    meta,
    cityHubLede(12, 3, sample.reg, code),
    answer.q,
    answer.a,
    stats,
    extras,
    faqs,
  ].join("\n");
  assert.doesNotMatch(blob, REASSURANCE, `${code} zero-citation copy:\n${blob}`);
  if (code === "OR") {
    assert.match(stats, /severity is not in the records we hold/);
  }
}

// TEST FIXTURE: Oakland 26 listed / 10 with a memory-care program. Not a live count.
// The full-list number is licensed homes. The 10 is only the memory-care clause.
{
  const glance = zeroGlance(26);
  const stats = cityGlanceStats(oakland, glance, "CDSS");
  const listed = stats[0];
  assert.ok(listed);
  assert.equal(listed.n, "26");
  assert.match(listed.label, /licensed homes listed in Oakland/);
  assert.doesNotMatch(listed.label, /memory care/i);
  const h1 = cityHubH1(oakland, 26, 10);
  const lede = cityHubLede(26, 10, "CDSS", "CA");
  assert.match(h1, /Licensed homes/);
  assert.match(h1, /for 26 homes/);
  assert.doesNotMatch(h1, /memory care facilities/i);
  assert.equal(
    lede.startsWith("26 licensed homes, including 10 with memory care on record."),
    true,
  );
  const rendered = [h1, lede, `${listed.n} ${listed.label}`].join(" ");
  assert.doesNotMatch(rendered, /26 (licensed )?memory care facilities/i);
  assert.doesNotMatch(rendered, /\b10 licensed homes\b/);
  assert.doesNotMatch(
    rendered,
    /does not offer memory care|clean record|clean inspection|\b0 citations\b|top-rated|\bbest\b/i,
  );
  assert.equal(cityHubLede(26, 0, "CDSS", "CA").includes("memory care"), false);
}

// Titles and metas must stay clear of grade, rank, and percentile claims.
const SERP_BANNED =
  /\btop \d+%|\bbottom \d+%|\bpercentiles?\b|\brank(?:ed|ing|ings)?\b|\bgrade\s+[A-F][+-]?\b|\b[A-F][+-]?\s+grade\b/i;
const serpSamples = [
  { region: oakland, n: 26, mc: 10 },
  { region: oakland, n: 26, mc: 0 },
  { region: sanDiego, n: 164, mc: 23 },
  { region: portland, n: 334, mc: 17 },
  { region: portland, n: 17, mc: 0 },
  { region: stPaul, n: 20, mc: 4 },
  { region: kc, n: 19, mc: 7 },
  { region: joplin, n: 8, mc: 3 },
  { region: duluth, n: 12, mc: 4 },
  { region: mesa, n: 145, mc: 10 },
  { region: seattle, n: 30, mc: 5 },
  { region: erie, n: 8, mc: 3 },
  { region: houston, n: 40, mc: 12 },
  { region: fresno, n: 8, mc: 0 },
  { region: city("CO", "denver", "Denver", "colorado", "Colorado"), n: 40, mc: 6 },
  { region: city("IL", "chicago", "Chicago", "illinois", "Illinois"), n: 40, mc: 9 },
  { region: city("UT", "provo", "Provo", "utah", "Utah"), n: 9, mc: 2 },
];
for (const sample of serpSamples) {
  for (const withCitation of [0, 3]) {
    const title = cityHubTitle(sample.region, sample.n, { memoryCareCount: sample.mc });
    const meta = cityHubMetaDescription({
      region: sample.region,
      listedCount: sample.n,
      withCitation,
      homesWithSeriousLast12: withCitation,
      homesWithTypeALast12: withCitation,
      regulatorAbbr: "REG",
      memoryCareCount: sample.mc,
    });
    assert.doesNotMatch(title, SERP_BANNED, title);
    assert.doesNotMatch(meta, SERP_BANNED, meta);
    const h1 = cityHubH1(sample.region, sample.n, sample.mc);
    assert.doesNotMatch(h1, SERP_BANNED, h1);
  }
}
for (const text of [
  careSettingCopy("CO").collectionName("Denver"),
  careSettingCopy("CO").h1Topic,
  EXCLUDED_HOMES_FOOTNOTE,
]) {
  assert.doesNotMatch(text, SERP_BANNED, text);
}

const caFaqs = buildCityFaqs(oakland, { totalCount: 26, facilitiesWithDeficiency: 4 });
assert.match(
  caFaqs.find((pair) => pair.q.startsWith("How does"))?.a ?? "",
  /does not publish letter grades/,
);
const orFaqs = buildCityFaqs(portland, { totalCount: 17, facilitiesWithDeficiency: 4 });
assert.match(
  orFaqs.find((pair) => pair.q.startsWith("How does"))?.a ?? "",
  /does not publish letter grades/,
);

const chicago = city("IL", "chicago", "Chicago", "illinois", "Illinois");
const provo = city("UT", "provo", "Provo", "utah", "Utah");
const BY_RECORD =
  "The By record control lists the fewest citations first. When the citation counts match, the home with more inspections on file comes first, then name. A home with no inspection on file is last.";
for (const region of [oakland, chicago]) {
  const rated = buildCityFaqs(region, { totalCount: 12, facilitiesWithDeficiency: 1 }).find((pair) =>
    /rated|ratings/.test(pair.q),
  );
  assert.ok(rated, region.name);
  assert.ok(rated.a.endsWith(BY_RECORD), rated.a);
  assert.doesNotMatch(rated.a, /referral|commission|paid placement/i);
}
for (const sample of [
  { region: oakland, n: 26, mc: 10, collection: "Licensed homes in Oakland" },
  { region: portland, n: 334, mc: 17, collection: "Licensed homes in Portland" },
  { region: joplin, n: 8, mc: 3, collection: "Licensed homes in Joplin" },
  { region: stPaul, n: 20, mc: 4, collection: "Licensed homes in St. Paul" },
  { region: chicago, n: 40, mc: 9, collection: "Licensed homes in Chicago" },
  { region: provo, n: 9, mc: 2, collection: "Licensed homes in Provo" },
]) {
  const setting = careSettingCopy(sample.region.state.code);
  assert.equal(setting.h1Topic, "Licensed homes");
  assert.equal(setting.collectionName(sample.region.name), sample.collection);
  assert.equal(
    cityHubH1(sample.region, sample.n, sample.mc),
    `Licensed homes in ${sample.region.name}, ${sample.region.state.code}: state inspection records for ${sample.n} homes`,
  );
  assert.doesNotMatch(cityHubH1(sample.region, sample.n, sample.mc), /Memory care/);
}

// The city page selects publishable homes. facilityListedOnHub does not
// read license type. quoteHomesOnPage only collapses same-name Pennsylvania
// rows. A home the publish rule would keep is on the city list.
function cityListKeeps(home: GateHome): boolean {
  const onHub = facilityListedOnHub({
    stateCode: home.stateCode,
    beds: home.beds,
    deficiencyCount: 0,
    inspectionCount: home.inspectionCount ?? 1,
  });
  const printed = quoteHomesOnPage(
    [
      {
        id: home.id,
        name: home.name ?? "Fixture Home",
        inspections: home.inspectionCount ?? 1,
        total_citations: 0,
      },
    ],
    home.stateCode,
  );
  return onHub && eligibleUnderNewGate(home) && printed.length === 1;
}

function listedFixture(patch: Partial<GateHome> & Pick<GateHome, "stateCode">): GateHome {
  return {
    id: `fixture-${patch.stateCode}`,
    beds: 20,
    servesMemoryCare: false,
    licenseStatus: "LICENSED",
    mcReviewStatus: null,
    fresh: true,
    publishable: false,
    passesValue: true,
    inspectionCount: 1,
    name: "Fixture Home",
    ...patch,
  };
}

// Personal Care is an assisted-living level, not Directed Care. The publish
// rule keys on ALH/ALC, so this home is listed and the heading cannot say
// the list is Directed Care.
const azPersonalCare = listedFixture({
  stateCode: "AZ",
  licenseType: "Assisted Living Home",
  name: "Mesa Personal Care Home",
});
assert.equal(azDirectedCareLicense("Personal Care"), false);
assert.equal(listingBucket(azPersonalCare), "elder");
assert.equal(cityListKeeps(azPersonalCare), true);
assert.equal(careSettingCopy("AZ").hubNoun, "licensed homes");
assert.equal(careSettingCopy("AZ").h1Topic, "Licensed homes");
assert.equal(careSettingCopy("AZ").collectionName("Mesa"), "Licensed homes in Mesa");

// A Washington ALF with no dementia credential is still an elder-care license.
const waPlainAlf = listedFixture({
  stateCode: "WA",
  licenseType: "ALF",
  waFacilityType: "ALF",
  name: "Seattle Assisted Living",
});
assert.equal(listingBucket(waPlainAlf), "elder");
assert.equal(cityListKeeps(waPlainAlf), true);
assert.equal(careSettingCopy("WA").h1Topic, "Licensed homes");
assert.equal(careSettingCopy("WA").collectionName("Seattle"), "Licensed homes in Seattle");

// A Pennsylvania nursing home is publishable and is not personal care or
// assisted living.
const paNursing = listedFixture({
  stateCode: "PA",
  licenseType: "NF",
  facilityType: "Nursing Home",
  name: "Erie Nursing Home",
});
assert.equal(listingBucket(paNursing), "nursing");
assert.equal(cityListKeeps(paNursing), true);
assert.equal(careSettingCopy("PA").h1Topic, "Licensed homes");
assert.equal(careSettingCopy("PA").collectionName("Erie"), "Licensed homes in Erie");

// Texas publishable is not recomputed from Alzheimer certification. A home
// that is already publishable stays on the list with a plain Type B license.
const txPlain = listedFixture({
  stateCode: "TX",
  publishable: true,
  licenseType: "TYPE B",
  name: "Houston Type B",
});
assert.equal(listingBucket(txPlain), "out");
assert.equal(cityListKeeps(txPlain), true);
assert.equal(careSettingCopy("TX").h1Topic, "Licensed homes");
assert.equal(careSettingCopy("TX").collectionName("Houston"), "Licensed homes in Houston");

// A license outside the elder and nursing buckets stays off the list.
const azOut = listedFixture({
  stateCode: "AZ",
  licenseType: "Adult Day Health",
  name: "Mesa Day Program",
});
assert.equal(listingBucket(azOut), "out");
assert.equal(cityListKeeps(azOut), false);

for (const code of ["AZ", "WA", "PA", "TX", "CA", "OR", "MO", "MN", "IL", "UT", "CO"]) {
  assert.equal(careSettingCopy(code).facilityNoun, "licensed home", code);
}
assert.equal(peerSetPhrase("AZ", "Arizona"), "Arizona licensed homes");
assert.equal(peerSetPhrase("WA", "Washington"), "Washington licensed homes");
assert.equal(peerSetPhrase("TX", "Texas"), "Texas licensed homes");
assert.equal(peerSetPhrase("CA", "California"), "California licensed homes");
assert.equal(peerSetPhrase("OR", "Oregon"), "Oregon licensed homes");
assert.equal(peerSetPhrase("CO", "Colorado"), "Colorado licensed homes");
assert.equal(peerSetPhrase("MO", "Missouri"), "Missouri licensed homes");
assert.equal(peerSetPhrase("IL", "Illinois"), "Illinois licensed homes");
assert.equal(peerSetPhrase("UT", "Utah"), "Utah licensed homes");
assert.equal(peerSetPhrase("PA", "Pennsylvania"), "Pennsylvania personal care and assisted living");
assert.equal(peerSetPhrase("MN", "Minnesota"), "Minnesota assisted living");
assert.equal(memoryCareCountClause("IL", 9), true);
assert.equal(memoryCareCountClause("IL", 0), false);
assert.equal(memoryCareCountClause("AZ", 9), false);

const chicagoLicense = buildCityFaqs(chicago, {
  totalCount: 40,
  facilitiesWithDeficiency: 2,
  memoryCareCount: 9,
}).find((pair) => pair.q.includes("Illinois"));
assert.match(chicagoLicense?.a ?? "", /every licensed home we hold records for/);
assert.match(chicagoLicense?.a ?? "", /including 9 with memory care on record/);
assert.doesNotMatch(chicagoLicense?.a ?? "", /indexes only|confirmed memory care or dementia focus/);
const chicagoNone = buildCityFaqs(chicago, {
  totalCount: 40,
  facilitiesWithDeficiency: 0,
  memoryCareCount: 0,
}).find((pair) => pair.q.includes("Illinois"));
assert.match(chicagoNone?.a ?? "", /40 licensed homes are on this page/);
assert.doesNotMatch(chicagoNone?.a ?? "", /memory care on record|indexes only|\b0\b/);

assert.equal(facilityPageNoun({ stateCode: "AZ", basisRecorded: true }), "Directed Care licensed home");
assert.equal(facilityPageNoun({ stateCode: "AZ", basisRecorded: false }), "licensed home");
assert.equal(
  facilityPageNoun({ stateCode: "WA", basisRecorded: true }),
  "licensed home that may serve residents with dementia",
);
assert.equal(facilityPageNoun({ stateCode: "WA", basisRecorded: false }), "licensed home");
assert.equal(facilityPageNoun({ stateCode: "PA", basisRecorded: false }), "licensed home");
assert.equal(facilityPageNoun({ stateCode: "PA", basisRecorded: true }), "licensed memory care home");
assert.equal(facilityPageNoun({ stateCode: "TX", basisRecorded: true }), "licensed memory care home");

assert.match(
  careSettingCopy("OR").licenseExplainer,
  /every publishable licensed home/,
);
assert.match(
  careSettingCopy("OR").licenseExplainer,
  /DHS Memory Care Endorsement under ORS 443\.886 is shown on a home's record when that home holds one/,
);
assert.doesNotMatch(careSettingCopy("OR").licenseExplainer, /homes here hold a DHS/);
assert.equal(
  careSettingCopy("CA").licenseExplainer,
  "A listed California home holds an RCFE, RCFE-CCRC, or Residential Care Elderly license, or it is a nursing home. Memory care is a label on that home's own record.",
);
for (const code of ["IL", "UT"]) {
  assert.match(careSettingCopy(code).licenseExplainer, /every publishable licensed home/);
  assert.match(
    careSettingCopy(code).licenseExplainer,
    /dementia-care label is shown on a home's record when the state file has one/,
  );
  assert.doesNotMatch(careSettingCopy(code).licenseExplainer, /license file for dementia care/);
}

const chicagoCounty = {
  ...chicago,
  kind: "county" as const,
};
const ilCityCost = buildCityFaqs(chicago, { totalCount: 40, facilitiesWithDeficiency: 1 }).find((pair) =>
  pair.q.startsWith("How much does memory care cost"),
);
const ilCountyCost = buildCityFaqs(chicagoCounty, { totalCount: 40, facilitiesWithDeficiency: 1 }).find((pair) =>
  pair.q.startsWith("How much does memory care cost"),
);
assert.match(ilCityCost?.a ?? "", /Assisted living in Chicago typically runs/);
assert.match(ilCityCost?.a ?? "", new RegExp(formatCostRange("IL", "city").replace(/[.*+?^${}()|[\]\\]/g, "\\$&")));
assert.match(ilCountyCost?.a ?? "", /Assisted living across Chicago typically runs/);
assert.match(ilCountyCost?.a ?? "", new RegExp(formatCostRange("IL", "county").replace(/[.*+?^${}()|[\]\\]/g, "\\$&")));
for (const text of [ilCityCost?.a ?? "", ilCountyCost?.a ?? ""]) {
  assert.match(text, /dementia-care label on its record is priced for that label/);
  assert.doesNotMatch(text, /confirmed dementia or memory care focus|dementia-specific programming/);
}

const caLicense = buildCityFaqs(oakland, { totalCount: 26, facilitiesWithDeficiency: 4 }).find((pair) =>
  pair.q.includes("California"),
);
const caVsNursing = buildCityFaqs(oakland, { totalCount: 26, facilitiesWithDeficiency: 4 }).find((pair) =>
  pair.q.startsWith("What's the difference"),
);
assert.match(caLicense?.a ?? "", /every publishable licensed home/);
assert.match(caLicense?.a ?? "", /RCFE, RCFE-CCRC, or Residential Care Elderly/);
assert.match(caLicense?.a ?? "", /nursing home/);
assert.doesNotMatch(caLicense?.a ?? "", /The facilities here are CDSS-licensed/);
assert.doesNotMatch(caVsNursing?.a ?? "", /Most California memory care indexed here/);
assert.doesNotMatch(caLicense?.a ?? "", /Most California memory care indexed here/);

const orCited = cityDirectAnswer({
  region: portland,
  glance: zeroGlance(17, { withCitation: 8, withCitationPct: 47 }),
  regulatorAbbr: "OR DHS",
  listedPrice: null,
});
assert.match(orCited.a, /8 of the 17 homes on this page/);
assert.doesNotMatch(orCited.a, /endorsed homes/);

const mnZero = zeroGlance(12, { dementiaLicenseCount: 0 });
const mnZeroAnswer = cityDirectAnswer({
  region: stPaul,
  glance: mnZero,
  regulatorAbbr: "MDH",
  listedPrice: null,
});
const mnZeroFaq = cityFaqExtras({ region: stPaul, glance: mnZero })
  .map((pair) => pair.a)
  .join("\n");
assert.doesNotMatch(mnZeroAnswer.a, /hold that license/);
assert.doesNotMatch(mnZeroFaq, /hold that license/);
assert.doesNotMatch(`${mnZeroAnswer.a}\n${mnZeroFaq}`, /\b0 of the\b/);
const mnSome = cityDirectAnswer({
  region: stPaul,
  glance: zeroGlance(12, { dementiaLicenseCount: 4 }),
  regulatorAbbr: "MDH",
  listedPrice: null,
});
assert.match(mnSome.a, /4 of the 12 St\. Paul homes on this page hold that license/);

// A credential named for the whole listed set. A per-home label does not match.
const WHOLE_LIST_CREDENTIAL = [
  /facilities here hold/i,
  /required for (?:any|all) (?:facility|facilities) indexed/i,
  /required for all indexed/i,
  /holders are indexed here/i,
  /indexed for all facilities listed here/i,
  /that serve people with dementia/i,
  /\bALF-DC\b/,
  /ALF with Dementia Care options/i,
  /licensed memory care facilities indexed/i,
  /all are regulated by PA DHS OLTL under 55 Pa Code Ch 2600/i,
  /most facilities here are regulated under/i,
  /facilities here are regulated by PA DHS OLTL under 55 Pa Code Ch 2600 and Ch 2800/i,
  /inspects all facilities here under/i,
  /records for endorsed facilities/i,
  /endorsement holders/i,
  /endorsement is necessary/i,
];

function wholeListCredentialClaim(text: string): string | null {
  for (const pattern of WHOLE_LIST_CREDENTIAL) {
    const hit = text.match(pattern);
    if (hit) return hit[0];
  }
  return null;
}

for (const text of [...cityIntroTexts(), ...countyIntroTexts()]) {
  const claim = wholeListCredentialClaim(text);
  assert.equal(claim, null, text.slice(0, 180));
}

const positiveClaims = [
  "Facilities here hold Oregon DHS Memory Care Endorsements.",
  "DHS Memory Care Endorsement status is required for any facility indexed here.",
  "HHSC Alzheimer Certification is required for all indexed facilities.",
  "DHS Memory Care Endorsement holders are indexed here.",
  "StarlynnCare lists homes that serve people with dementia.",
  "MDH inspection records for ALF-DC facilities.",
];
for (const text of positiveClaims) {
  assert.ok(wholeListCredentialClaim(text), text);
}

const negativeClaims = [
  "HHSC Alzheimer Certification is shown on a home's record when the home holds one.",
  "An Oregon DHS Memory Care Endorsement is shown on a home's record when the home holds one.",
  "Check whether facilities hold a Special Care or Secure Dementia Care Unit designation in the DHS directory.",
  "PA DHS OLTL regulates all licensed Personal Care Homes and Assisted Living Residences in the city under 55 Pa Code.",
  "Washington DSHS inspection records (indexed here) and Oregon DHS records use different frameworks.",
  "A small number of those skilled nursing facilities are indexed here.",
];
for (const text of negativeClaims) {
  assert.equal(wholeListCredentialClaim(text), null, text);
}

const alamedaIntro = countyIntroTexts().find((text) =>
  text.startsWith("Alameda County stretches"),
);
assert.ok(alamedaIntro);
assert.equal(
  alamedaIntro.includes(
    "Memory care is a label on a home's record when the home holds one.",
  ),
  true,
);
assert.equal(/\b(?:more|most|largest|than)\b/i.test(alamedaIntro), false);

for (const text of countyIntroTexts()) {
  assert.equal(/more .* capacity/i.test(text), false, text.slice(0, 160));
}

assert.equal(
  /\b(?:more|most|largest|than)\b/i.test(
    "Memory care is a label on a home's record when the home holds one.",
  ),
  false,
);
assert.equal(
  /more .* capacity/i.test(
    "The county has more CDSS-regulated dementia care capacity than most California counties.",
  ),
  true,
);

console.log("city hub accuracy checks passed");
