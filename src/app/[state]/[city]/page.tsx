import type { Metadata } from "next";
import Link from "next/link";
import { notFound, permanentRedirect } from "next/navigation";
import { legacyProfilePath } from "@/lib/facility/legacyProfilePath";
import { connection } from "next/server";
import { SiteNav } from "@/components/site/SiteNav";
import { SiteFooter } from "@/components/site/SiteFooter";
import { GovernanceBar } from "@/components/site/GovernanceBar";
import { SectionHead } from "@/components/editorial/SectionHead";
import { CA_ALW_LIST_HREF, CA_ALW_PAYS_NOTE, caAlwHubHomes, caAlwListedOn } from "@/lib/facility/caAlw";
import { StatBlock, type StatItem } from "@/components/editorial/StatBlock";
import { DataFootnote } from "@/components/editorial/DataFootnote";
import { UpdatedStamp } from "@/components/editorial/UpdatedStamp";
import { FacilityListClient, type ListFacility } from "@/components/facility/FacilityListClient";
import { AreaWatchModal } from "@/components/facility/AreaWatchModal";
import { SiblingCityHubLinks } from "@/components/facility/SiblingCityHubLinks";
import { HubFaqSection } from "@/components/facility/HubFaqSection";
import { tryPublicSupabaseClient } from "@/lib/supabase/server";
import { loadCityHubSource } from "@/lib/city-hub/loadCityHubSource";
import { JsonLd } from "@/components/seo/JsonLd";
import { canonicalFor } from "@/lib/seo/canonical";
import { getRegulatorPrimer } from "@/lib/content/regulatorPrimer";
import {
  buildBreadcrumbList,
  buildCollectionPageSchema,
  buildFaqSchemaFromPairs,
  buildItemListSchema,
  buildSpeakableSchema,
  buildWebPageWithReviewer,
} from "@/lib/seo/schema";
import { buildCityFaqs } from "@/lib/content/cityFaqs";
import { formatCopyDate } from "@/lib/facility/pageCopy";
import { pluralWord, pluralize } from "@/lib/copy/pluralize";
import { cityStatSource } from "@/lib/stateHubConfigs";
import { REGULATOR_ABBR, clipMetaDescription } from "@/lib/seo/meta";
import {
  INSPECTION_RECORDS_UNAVAILABLE,
  unavailableCityHubTitle,
} from "@/lib/facility/recordAvailability";
import { formatFacilityName } from "@/lib/facility/displayName";
import { dementiaAcceptanceTier, memoryCareBasis } from "@/lib/facility/memoryCareBasis";
import { otherLicensedSectionTitle } from "@/lib/facility/peerCohort";
import { careSettingCopy, cityHubCardGroup, listCareChip, listedInMemoryCareGroup } from "@/lib/city-hub/careSetting";
import { finalizeJsonLd, gateApplies, headlineLabel } from "@/lib/quality/gate";
import {
  cityDirectAnswer,
  cityFaqExtras,
  cityGlanceStats,
  cityHubH1,
  cityHubLede,
  cityHubMetaDescription,
  cityHubMetaWithCitation,
  cityHubTitle,
  EXCLUDED_HOMES_FOOTNOTE,
} from "@/lib/city-hub/copy";
import { computeCityHubGlance, recentSeriousHomes } from "@/lib/city-hub/stats";
import { quoteHomesOnPage } from "@/lib/city-hub/dedupe";
import { displayMunicipality } from "@/lib/city-hub/municipality";
import { localHelpFor } from "@/lib/city-hub/localHelp";
import { CityDirectAnswer } from "@/components/city-hub/CityDirectAnswer";
import { CityRelatedGuides } from "@/components/city-hub/CityRelatedGuides";
import { CityLocalHelp } from "@/components/city-hub/CityLocalHelp";
import { CityAreasServed } from "@/components/city-hub/CityAreasServed";
import { coloradoFindingsChunks, findingsCopy } from "@/lib/city-hub/findings";
import { listLicenseLabel } from "@/lib/city-hub/licenseLabel";
import { areasServedFor, displayCountyCrumb, nearbyHubsFor } from "@/lib/city-hub/areas";
import { isSeriousCityFinding } from "@/lib/city-hub/stats";
import { RecentSeriousCitations } from "@/components/city-hub/RecentSeriousCitations";
import type { CareCategory } from "@/lib/types";
import { summarizeCityHubSource } from "@/lib/regionsHubCount";
import {
  isCountableCitationFor,
  omitOregonCitationFaqs,
  omitOregonCitationStatItems,
  orHomeWithholdsCitationClaims,
  withholdOregonCitationGlance,
} from "@/lib/facility/orHold";
import { homesForCityHubGrid, homesForCityIndex, rankHubFacilities } from "@/lib/facility/hubPreview";
import { contentAliasFields, facilityDisplayName } from "@/lib/facility/aliases";
import { CityHomeIndex } from "@/components/facility/CityHomeIndex";
import {
  RecentInspectionReports,
  type RecentReport,
} from "@/components/facility/RecentInspectionReports";
import { displayCityName } from "@/lib/resolveListingRegion";
import { isUsableInspectionDate } from "@/lib/data/inspectionDates";
import { collectInPages } from "@/lib/data/pageSelect";
import { parentCountyForCity } from "@/lib/regions";
import { cityIntroForRegion, countyIntroParasForRegion } from "@/lib/content/cityIntros";
import { formatCostRange, formatCurrency, getStateCostBand } from "@/lib/content/stateCostBands";
import { cityMemoryCareBand } from "@/lib/cost/costBand";
import { loadFacilityCosts } from "@/lib/cost/loadFacilityCosts";
import { HubEligibility } from "@/components/hub/HubEligibility";
import { HubDifferentiators, type RegionHubStats } from "@/components/editorial/HubDifferentiators";

export const revalidate = 604800;
export const maxDuration = 60;
// Empty generateStaticParams marks this segment ISR. Nothing is built ahead
// of time. An unknown city is rendered on demand, and a healthy response is
// stored for seven days. An ingest rebuilds the cities it touched. A failed
// facility read calls connection(), which throws DynamicServerError. A cold
// failure returns HTTP 500, not the 200 noindex notice.
export const dynamicParams = true;
export function generateStaticParams(): Array<{ state: string; city: string }> {
  return [];
}

type PageProps = {
  params: Promise<{ state: string; city: string }>;
};

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const { state: stateSlug, city: regionSlug } = await params;
  const source = await loadCityHubSource(stateSlug, regionSlug);
  if (source.status === "not_found") {
    if (source.degraded) await connection();
    return { title: "Region not found | StarlynnCare" };
  }
  if (source.status === "ready" && source.degraded && !source.servedStale) await connection();
  const region = source.region;

  // Thin hub guardrail: empty regions 404 — avoids indexing placeholder shells (CA + future states).
  // The page calls the same loader, so this does not run the facility query twice.
  let totalCount = 0;
  let withDeficiency: number | null = 0;
  let dementiaLicenseCount = 0;
  let memoryCareCount = 0;
  let memoryCareWithCitation: number | null = 0;
  let hubNoindex = false;
  if (source.status === "ready") {
    const summary = summarizeCityHubSource(source);
    // Only 404 on a confirmed empty hub. A transient Supabase error used to
    // return totalCount: 0 and get cached as not-found for up to revalidate.
    if (!summary.fetchError && summary.totalCount === 0) notFound();
    totalCount = summary.indexableFacilityCount;
    withDeficiency = summary.withDeficiency;
    dementiaLicenseCount = summary.dementiaLicenseCount;
    memoryCareCount = summary.memoryCareCount;
    memoryCareWithCitation = summary.memoryCareWithCitation;
    hubNoindex =
      !summary.fetchError &&
      summary.totalCount > 0 &&
      summary.indexableFacilityCount === 0;
  }

  const canonical = canonicalFor(`/${region.state.slug}/${region.slug}`);
  const reg = REGULATOR_ABBR[region.state.code] ?? "state";
  const summaryForFlags = source.status === "ready" ? summarizeCityHubSource(source) : null;
  const hubUnavailable =
    source.status === "ready" &&
    source.degraded &&
    !source.servedStale &&
    Boolean(summaryForFlags?.fetchError);
  const citationReadsFailed =
    source.status === "ready" &&
    !source.servedStale &&
    (source.inspectionError != null || source.deficiencyError != null);
  const neutralTitle = unavailableCityHubTitle(region.name, region.state.code);
  const metaTitle = hubUnavailable
    ? neutralTitle
    : cityHubTitle(region, totalCount, { dementiaLicenseCount, memoryCareCount });
  const desc =
    hubUnavailable || citationReadsFailed
      ? clipMetaDescription(`${neutralTitle}. ${INSPECTION_RECORDS_UNAVAILABLE}`)
      : cityHubMetaDescription({
          region,
          listedCount: totalCount,
          withCitation: cityHubMetaWithCitation(
            region.state.code,
            memoryCareCount,
            orHomeWithholdsCitationClaims({ state: region.state.code }) ? 0 : (withDeficiency ?? 0),
            orHomeWithholdsCitationClaims({ state: region.state.code }) ? 0 : (memoryCareWithCitation ?? 0),
          ),
          regulatorAbbr: reg,
          memoryCareCount,
        });
  return {
    title: metaTitle,
    description: desc,
    alternates: { canonical },
    ...(hubUnavailable || hubNoindex ? { robots: { index: false, follow: true } } : {}),
    openGraph: {
      title: metaTitle,
      description: desc,
      url: canonical,
      type: "website",
      images: [{ url: "/og-default.png", width: 1200, height: 630, alt: "StarlynnCare" }],
    },
    twitter: {
      card: "summary_large_image",
      title: metaTitle,
      description: desc,
      images: ["/og-default.png"],
    },
  };
}

// ─────────────────────────────────────────────────────────────────────────────
// Page
// ─────────────────────────────────────────────────────────────────────────────

export default async function RegionPage({ params }: PageProps) {
  const { state: stateSlug, city: regionSlug } = await params;

  const supabase = tryPublicSupabaseClient();
  const source = await loadCityHubSource(stateSlug, regionSlug);
  if (source.status === "not_found") {
    if (source.degraded) await connection();
    // An old /{state}/{facility-slug} profile URL: send it to the current profile.
    if (!source.degraded) {
      const legacy = await legacyProfilePath(supabase, stateSlug, regionSlug);
      if (legacy) permanentRedirect(legacy);
    }
    notFound();
  }
  if (source.status === "ready" && source.degraded && !source.servedStale) await connection();
  const citationReadsFailed =
    source.status === "ready" &&
    !source.servedStale &&
    (source.inspectionError != null || source.deficiencyError != null);
  const region = source.region;
  const isCounty = region.kind === "county";
  const reg = REGULATOR_ABBR[region.state.code] ?? "state";
  // For city pages: look up parent county so we can show a county breadcrumb link
  const parentCounty = !isCounty
    ? parentCountyForCity(region.state.code, region.slug)
    : null;
  let facilities: ListFacility[] = [];
  let fetchError: string | null = null;
  // Newest cited visit per home, for the "Recent reports" block on city pages.
  let recentReports: RecentReport[] = [];
  const allInspData: Array<{ id: string; facility_id: string; inspection_date: string }> = [];
  const allDefs: Array<{
    inspection_id: string;
    class: string | null;
    severity: number | null;
    code: string | null;
  }> = [];
  const unclassifiedCitByFac = new Map<string, number>();

  if (source.status === "unconfigured") {
    fetchError = "Supabase is not configured.";
  } else if (source.facilityError || source.extraError) {
    fetchError = source.facilityError || source.extraError;
  } else {
    const raw = source.facilitiesPageOrder;
    allInspData.push(...source.inspections);
    allDefs.push(...source.deficiencies);

    if (raw.length > 0) {
        const cutoff3y = new Date();
        cutoff3y.setFullYear(cutoff3y.getFullYear() - 3);
        const cutoff3yStr = cutoff3y.toISOString().split("T")[0];

        const inspCountByFac = new Map<string, number>();
        const recentInspCountByFac = new Map<string, number>();
        const inspFacMap = new Map<string, string>();
        for (const i of allInspData) {
          if (!isUsableInspectionDate(i.inspection_date)) continue;
          inspCountByFac.set(i.facility_id, (inspCountByFac.get(i.facility_id) ?? 0) + 1);
          inspFacMap.set(i.id, i.facility_id);
          if (i.inspection_date >= cutoff3yStr) {
            recentInspCountByFac.set(i.facility_id, (recentInspCountByFac.get(i.facility_id) ?? 0) + 1);
          }
        }

        const totalCitByFac = new Map<string, number>();
        const seriousCitByFac = new Map<string, number>();
        for (const d of allDefs) {
          const fid = inspFacMap.get(d.inspection_id);
          if (!fid) continue;
          if (!isCountableCitationFor(region.state.code, d.code)) continue;
          totalCitByFac.set(fid, (totalCitByFac.get(fid) ?? 0) + 1);
          // Type A class OR severity >= 3 — handles whichever field the ingest populates.
          const isSerious = isSeriousCityFinding(d, region.state.code);
          if (isSerious) {
            seriousCitByFac.set(fid, (seriousCitByFac.get(fid) ?? 0) + 1);
          }
          if (d.class === null && d.severity === null) {
            unclassifiedCitByFac.set(fid, (unclassifiedCitByFac.get(fid) ?? 0) + 1);
          }
        }

        // A home's latest visit in the last three years that cited something. Same
        // window and same test as the sitemap rule for its /inspections page.
        const findingsByInsp = new Map<string, number>();
        for (const d of allDefs) {
          if (!isCountableCitationFor(region.state.code, d.code)) continue;
          findingsByInsp.set(d.inspection_id, (findingsByInsp.get(d.inspection_id) ?? 0) + 1);
        }
        const latestCited = new Map<string, { date: string; findings: number }>();
        for (const i of allInspData) {
          const findings = findingsByInsp.get(i.id) ?? 0;
          if (findings === 0 || i.inspection_date < cutoff3yStr) continue;
          const best = latestCited.get(i.facility_id);
          if (!best || i.inspection_date > best.date || (i.inspection_date === best.date && findings > best.findings)) {
            latestCited.set(i.facility_id, { date: i.inspection_date, findings });
          }
        }
        recentReports = raw
          .flatMap((f) => {
            const latest = latestCited.get(f.id);
            return latest
              ? [{ id: f.id, name: f.name, slug: f.slug, city_slug: f.city_slug, ...latest }]
              : [];
          })
          .sort((a, b) => b.date.localeCompare(a.date) || b.findings - a.findings)
          .slice(0, 8);

        facilities = raw.map((f) => {
          const basisInput = {
            state_code: region.state.code,
            memory_care_disclosure_source: f.memory_care_disclosure_source,
            ca_cdss_client_served: f.ca_cdss_client_served ?? null,
            mc_designation_type: f.mc_designation_type,
            mce_endorsed: f.mce_endorsed,
            wa_memory_care_certified: f.wa_memory_care_certified,
            wa_earc_sdc_contracted: f.wa_earc_sdc_contracted,
            wa_dementia_care_contract: f.wa_dementia_care_contract,
            wa_dementia_specialty: f.wa_dementia_specialty,
            wa_facility_type: f.wa_facility_type,
            wa_contract_types: f.wa_contract_types,
            mc_program_confirmed: f.mc_program_confirmed,
            mc_program_source_url: f.mc_program_source_url,
            mc_program_quote: f.mc_program_quote,
            mc_review_notes: f.mc_review_notes,
            tx_alzheimer_certified: f.tx_alzheimer_certified,
            il_dementia_program_flag: f.il_dementia_program_flag,
            mn_dementia_care_licensed: f.mn_dementia_care_licensed,
            mo_alzheimer_scu: f.mo_alzheimer_scu,
            az_memory_care_endorsed: f.az_memory_care_endorsed,
            az_mc_subclass: f.az_mc_subclass,
            az_license_level: f.az_license_level,
            license_type: f.license_type,
            secure_beds: f.secure_beds,
          };
          const basis = memoryCareBasis(basisInput);
          const tier = dementiaAcceptanceTier(basisInput);
          const muni = displayMunicipality({
            stateCode: region.state.code,
            zip: f.zip,
            name: f.name,
            citySlug: f.city_slug,
          });
          return {
            id: f.id,
            name: formatFacilityName(f.name),
            city: muni?.name ?? displayCityName(f.city, f.city_slug),
            street: f.street,
            zip: f.zip,
            city_slug: f.city_slug,
            slug: f.slug,
            beds: f.beds,
            care_category: f.care_category as CareCategory,
            photo_url: f.photo_url,
            capacity_tier: f.capacity_tier,
            serves_memory_care: f.serves_memory_care,
            memory_care_disclosure_filed: f.memory_care_disclosure_filed,
            tx_alzheimer_certified: Boolean(f.tx_alzheimer_certified),
            inspections: inspCountByFac.get(f.id) ?? 0,
            total_citations: totalCitByFac.get(f.id) ?? 0,
            serious_citations: seriousCitByFac.get(f.id) ?? 0,
            limitedHistory: (recentInspCountByFac.get(f.id) ?? 0) < 4,
            careChip: listCareChip({ stateCode: region.state.code, basis, tier }),
            licenseLabel: listLicenseLabel({
              stateCode: region.state.code,
              care_category: f.care_category as CareCategory,
              license_type: f.license_type,
              mo_level_of_care: f.mo_level_of_care,
              mn_dementia_care_licensed: f.mn_dementia_care_licensed,
              az_license_level: f.az_license_level,
            }),
            license_type: f.license_type,
            mo_level_of_care: f.mo_level_of_care,
            mn_dementia_care_licensed: f.mn_dementia_care_licensed,
            wa_dementia_care_contract: f.wa_dementia_care_contract,
            wa_earc_sdc_contracted: f.wa_earc_sdc_contracted,
            az_mc_subclass: f.az_mc_subclass,
            az_license_level: f.az_license_level,
            az_memory_care_endorsed: f.az_memory_care_endorsed,
            mc_designation_type: f.mc_designation_type,
            ...contentAliasFields(f.content),
            ...(gateApplies(region.state.code)
              ? {
                  gateTier: headlineLabel({
                    state_code: region.state.code,
                    name: f.name,
                    license_type: f.license_type,
                    mce_endorsed: f.mce_endorsed,
                    mn_dementia_care_licensed: f.mn_dementia_care_licensed,
                    mc_designation_type: f.mc_designation_type,
                    secure_beds: f.secure_beds,
                    il_dementia_program_flag: f.il_dementia_program_flag,
                    mo_alzheimer_scu: f.mo_alzheimer_scu,
                    mo_level_of_care: f.mo_level_of_care,
                    tx_alzheimer_certified: f.tx_alzheimer_certified,
                    wa_memory_care_certified: f.wa_memory_care_certified,
                    wa_dementia_care_contract: f.wa_dementia_care_contract,
                    wa_earc_sdc_contracted: f.wa_earc_sdc_contracted,
                    wa_dementia_specialty: f.wa_dementia_specialty,
                    wa_facility_type: f.wa_facility_type,
                    ca_cdss_client_served: f.ca_cdss_client_served,
                    az_license_level: f.az_license_level,
                    az_memory_care_endorsed: f.az_memory_care_endorsed,
                  }).tier,
                }
              : {}),
          };
        });
        recentReports = recentReports.map((r) => ({ ...r, name: formatFacilityName(r.name) }));
      }
    }

  // Hub differentiators RPC — runs in parallel with the date queries below.
  // Returns a single row; result is null when Supabase is unavailable.
  let hubStats: RegionHubStats | null = null;
  if (supabase) {
    const { data: hubStatsRows, error: hubStatsError } = await supabase
      .rpc("region_hub_stats", {
        p_state_code: region.state.code,
        p_city_slugs: region.citySlugs as unknown as string[],
      })
      .limit(1);
    if (hubStatsError) {
      // The home list is already loaded. Omitting this block keeps the page
      // a normal cached response. connection() here was a 500, which crawlers
      // then requested again.
      console.error(`[hub] region_hub_stats failed: ${hubStatsError.message}`);
    } else {
      hubStats = (hubStatsRows as RegionHubStats[] | null)?.[0] ?? null;
    }
  }

  const totalCount = facilities.length;
  const indexedHomes = citationReadsFailed
    ? [...facilities].sort((a, b) => a.name.localeCompare(b.name))
    : homesForCityIndex(facilities, region.state.code);
  const listedHomes = quoteHomesOnPage(indexedHomes, region.state.code);
  const listedCount = listedHomes.length;
  const homeInMemoryCare = (f: (typeof listedHomes)[number]) =>
    listedInMemoryCareGroup({
      stateSlug: region.state.slug,
      careChip: f.careChip,
      servesMemoryCare: f.serves_memory_care,
      memoryCareDisclosureFiled: f.memory_care_disclosure_filed,
      txAlzheimerCertified: f.tx_alzheimer_certified,
      azLicenseLevel: f.az_license_level,
    });
  const memoryCareHomes = listedHomes.filter(homeInMemoryCare);
  // DHCS Assisted Living Waiver homes among this hub's published rows (CA only).
  const hubDisplayName = (f: { name: string; content: unknown }) =>
    facilityDisplayName({ name: f.name, ...contentAliasFields(f.content) });
  const alwHub =
    source.status === "ready" && !fetchError
      ? caAlwHubHomes(region.state.code, source.facilitiesPageOrder, hubDisplayName)
      : null;
  const alwHubOn = caAlwListedOn(alwHub?.listedAsOf);
  const otherLicensedHomes = listedHomes.filter((f) => !homeInMemoryCare(f));
  const memoryCareCount = memoryCareHomes.length;
  const smallSectionCount = listedHomes.filter(
    (f) =>
      cityHubCardGroup({
        careChip: f.careChip,
        capacityTier: f.capacity_tier,
        inMemoryCareGroup: listedInMemoryCareGroup({
          stateSlug: region.state.slug,
          careChip: f.careChip,
          servesMemoryCare: f.serves_memory_care,
          memoryCareDisclosureFiled: f.memory_care_disclosure_filed,
          txAlzheimerCertified: f.tx_alzheimer_certified,
          azLicenseLevel: f.az_license_level,
        }),
      }) === "small",
  ).length;
  const excludedCount = Math.max(0, totalCount - listedCount);
  const countableDefs = allDefs.filter((row) => isCountableCitationFor(region.state.code, row.code));
  const glance = computeCityHubGlance({
    listed: listedHomes,
    publishableCount: totalCount,
    inspections: allInspData,
    deficiencies: countableDefs,
    stateCode: region.state.code,
  });
  const publicGlance = withholdOregonCitationGlance(region.state.code, glance);
  const orClaimsHidden = orHomeWithholdsCitationClaims({ state: region.state.code });
  const recentSerious = !isCounty
    ? recentSeriousHomes(listedHomes, allInspData, allDefs, 8, region.state.code)
    : [];
  const setting = careSettingCopy(region.state.code);
  const localHelp = !isCounty ? localHelpFor(region.state.code, region.slug) : null;
  const cityCostEarly =
    !isCounty && !fetchError && region.state.code !== "CO"
      ? cityMemoryCareBand(await loadFacilityCosts(facilities.map((f) => f.id)))
      : null;
  const answer = !isCounty
    ? cityDirectAnswer({
        region,
        glance: publicGlance,
        regulatorAbbr: reg,
        listedPrice: cityCostEarly
          ? {
              low: formatCurrency(cityCostEarly.band.low),
              high: formatCurrency(cityCostEarly.band.high),
              homes: cityCostEarly.homes,
            }
          : null,
      })
    : null;

  // PA county figures from deficiency rows already loaded. The 3-year window
  // is the same cutoff the city page uses for recent visits.
  const paCutoff = new Date();
  paCutoff.setFullYear(paCutoff.getFullYear() - 3);
  const paCutoffStr = paCutoff.toISOString().split("T")[0];
  const paInspById = new Map(allInspData.map((row) => [row.id, row]));
  let paLastCitation: string | null = null;
  let paWindowCitations = 0;
  let paHeldCitations = 0;
  let paOlderCitation = false;
  let paWindowSevere = 0;
  let paWindowSeverity4 = 0;
  const paWindowSeriousByFac = new Map<string, number>();
  for (const row of allDefs) {
    const visit = paInspById.get(row.inspection_id);
    if (!visit || !isUsableInspectionDate(visit.inspection_date)) continue;
    const inWindow = visit.inspection_date >= paCutoffStr;
    if (isCountableCitationFor(region.state.code, row.code)) {
      paHeldCitations += 1;
      if (inWindow) paWindowCitations += 1;
      else paOlderCitation = true;
      if (!paLastCitation || visit.inspection_date > paLastCitation) {
        paLastCitation = visit.inspection_date;
      }
    }
    if (isSeriousCityFinding(row, region.state.code) && inWindow) {
      paWindowSevere += 1;
      paWindowSeriousByFac.set(
        visit.facility_id,
        (paWindowSeriousByFac.get(visit.facility_id) ?? 0) + 1,
      );
    }
    if ((row.severity ?? 0) >= 4 && inWindow) paWindowSeverity4 += 1;
  }
  const paAvgSevere =
    totalCount > 0 ? Math.round((paWindowSevere / totalCount) * 10) / 10 : 0;
  const paLastCitationLabel =
    paOlderCitation && paLastCitation ? `Last citation ${formatCopyDate(paLastCitation)}` : undefined;
  const paMostCited = facilities
    .map((facility) => ({
      ...facility,
      windowSerious: paWindowSeriousByFac.get(facility.id) ?? 0,
    }))
    .filter((facility) => facility.windowSerious > 0)
    .sort(
      (a, b) => b.windowSerious - a.windowSerious || a.name.localeCompare(b.name),
    );
  const paMostCitedShown: typeof paMostCited = [];
  for (const facility of paMostCited) {
    if (
      paMostCitedShown.length >= 5 &&
      facility.windowSerious !== paMostCitedShown[paMostCitedShown.length - 1].windowSerious
    ) {
      break;
    }
    paMostCitedShown.push(facility);
  }
  const paSeriousPositions = paMostCitedShown.map((facility, index) => {
    if (index > 0 && facility.windowSerious === paMostCitedShown[index - 1].windowSerious) {
      return paMostCitedShown
        .slice(0, index)
        .findIndex((row) => row.windowSerious === facility.windowSerious) + 1;
    }
    return index + 1;
  });

  if (!fetchError && totalCount === 0) {
    notFound();
  }

  type TrendFacility = {
    id: string;
    name: string;
    slug: string;
    city_slug: string;
    typeACount: number;
  };

  let countyTrendRows: TrendFacility[] = [];
  if (
    region.kind === "county" &&
    totalCount > 0 &&
    supabase &&
    region.state.code === "CA" &&
    facilities.length > 0
  ) {
    const ids = facilities.map((f) => f.id);
    const twelveMonthsAgo = new Date();
    twelveMonthsAgo.setMonth(twelveMonthsAgo.getMonth() - 12);
    const isoDate = twelveMonthsAgo.toISOString().split("T")[0];

    // Chunk to avoid URL-length limits; date filter reduces rows but county
    // pages can still have 100+ facilities in scope.
    const TREND_INSP_CHUNK = 150;
    const trendInspRows: Array<{ id: string; facility_id: string }> = [];
    for (let ci = 0; ci < ids.length; ci += TREND_INSP_CHUNK) {
      const chunk = ids.slice(ci, ci + TREND_INSP_CHUNK);
      const trendPage = await collectInPages<{ id: string; facility_id: string }>((from, to) =>
        supabase
          .from("inspections")
          .select("id, facility_id")
          .in("facility_id", chunk)
          .gte("inspection_date", isoDate)
          .order("id", { ascending: true })
          .range(from, to),
      );
      if (trendPage.error) {
        console.error(`[hub] county trend inspections failed: ${trendPage.error}`);
        await connection();
        break;
      }
      trendInspRows.push(...trendPage.rows);
    }

    const facilityByInsp = new Map(
      trendInspRows.map((r) => [r.id, r.facility_id]),
    );
    const inspIds = trendInspRows.map((r) => r.id);

    const typeAByFac = new Map<string, number>();
    const TREND_CHUNK = 200;
    for (let ti = 0; ti < inspIds.length; ti += TREND_CHUNK) {
      const chunk = inspIds.slice(ti, ti + TREND_CHUNK);
      const { data: defs, error: trendDefError } = await supabase
        .from("deficiencies")
        .select("inspection_id")
        .in("inspection_id", chunk)
        .gte("severity", 3);
      if (trendDefError) {
        console.error(`[hub] county trend deficiencies failed: ${trendDefError.message}`);
        await connection();
        break;
      }
      for (const d of defs ?? []) {
        const fid = facilityByInsp.get(d.inspection_id as string);
        if (!fid) continue;
        typeAByFac.set(fid, (typeAByFac.get(fid) ?? 0) + 1);
      }
    }

    const facById = new Map(facilities.map((f) => [f.id, f]));
    countyTrendRows = [...typeAByFac.entries()]
      .filter(([, n]) => n > 0)
      .map(([fid, typeACount]) => {
        const f = facById.get(fid);
        if (!f) return null;
        return {
          id: f.id,
          name: f.name,
          slug: f.slug,
          city_slug: f.city_slug,
          typeACount,
        };
      })
      .filter((x): x is TrendFacility => x != null)
      .sort((a, b) => b.typeACount - a.typeACount || a.name.localeCompare(b.name));
  }

  const pageUrl = canonicalFor(`/${region.state.slug}/${region.slug}`);
  const neutralTitle = unavailableCityHubTitle(region.name, region.state.code);
  const pageTitle = fetchError
    ? neutralTitle
    : cityHubTitle(region, listedCount, {
        dementiaLicenseCount: glance.dementiaLicenseCount,
        memoryCareCount,
      });
  const memoryCareWithCitation = memoryCareHomes.filter((f) => f.total_citations > 0).length;
  const pageDesc = fetchError || citationReadsFailed
    ? clipMetaDescription(`${neutralTitle}. ${INSPECTION_RECORDS_UNAVAILABLE}`)
    : cityHubMetaDescription({
    region,
    listedCount,
    withCitation: cityHubMetaWithCitation(
      region.state.code,
      memoryCareCount,
      orClaimsHidden ? 0 : publicGlance.withCitation,
      orClaimsHidden ? 0 : memoryCareWithCitation,
    ),
    homesWithSeriousLast12: glance.severityMeasured ? glance.homesWithSeriousLast12 : undefined,
    homesWithTypeALast12: glance.homesWithTypeALast12,
    regulatorAbbr: reg,
    memoryCareCount,
  });

  const findingsVocab = findingsCopy(region.state.code);

  // Stat-block source. Texas used to fall through to CDSS.
  const stateDataSrc = cityStatSource(region.state.slug);
  const listedNoun = pluralWord(
    listedCount,
    setting.hubNoun.replace(/homes$/, "home"),
    setting.hubNoun,
  );

  // States where we have row-level deficiency data (deficiencies table populated).
  const HAS_DEFICIENCY_TABLE = new Set(["CA", "WA", "OR", "MN", "PA", "AZ", "MO", "CO"]);
  const hubRank = rankHubFacilities(listedHomes);
  const toItem = (f: (typeof listedHomes)[number]) => ({
    name: f.name,
    url: canonicalFor(`/${region.state.slug}/${f.city_slug}/${f.slug}`),
    facilityId: f.id,
    street: f.street,
    city: f.city ?? displayCityName(f.city, f.city_slug),
    postalCode: f.zip,
    addressRegion: region.state.name,
  });
  const itemListFacilities = listedHomes.map(toItem);
  const otherItemListFacilities = otherLicensedHomes.map(toItem);
  // Opening cards are the fullest records. Small homes and both Washington
  // tier sections are passed in full so those sections are complete. A
  // tier chip keeps the home out of Small homes.
  const hubPreview = homesForCityHubGrid(listedHomes, region.state.slug).map((f) => ({
    ...f,
    city: f.city ?? displayCityName(f.city, f.city_slug),
  }));
  // Any countable citation. Texas and the other states describe this count.
  // Colorado's severity sentence uses homesWithSeriousFinding instead.
  // serious_citations survives quoteHomesOnPage (it keeps the facility object).
  const homesWithAnyCitation = listedHomes.filter((f) => f.total_citations > 0).length;
  const homesWithSeriousFinding = listedHomes.filter((f) => f.serious_citations > 0).length;
  const unclassifiedCitations = listedHomes.reduce(
    (sum, home) => sum + (unclassifiedCitByFac.get(home.id) ?? 0),
    0,
  );
  const cityCost = cityCostEarly;
  const severePct =
    listedCount > 0 ? Math.round((homesWithAnyCitation / listedCount) * 100) : 0;

  // Real ingest-derived "as of" date — the latest `facilities.updated_at` for this region's
  // publishable rows. Falls back to null if Supabase is unreachable so the footnote omits
  // a date rather than misleadingly showing the build/deploy date.
  let findingsDate: string | null = null;
  let firstPublishedAt: string | null = null;
  if (supabase) {
    const [refreshRow, firstRow] = await Promise.all([
      supabase
        .from("facilities")
        .select("updated_at")
        .eq("state_code", region.state.code)
        .eq("publishable", true)
        .in("city_slug", region.citySlugs as unknown as string[])
        .order("updated_at", { ascending: false })
        .limit(1)
        .maybeSingle(),
      supabase
        .from("facilities")
        .select("created_at")
        .eq("state_code", region.state.code)
        .eq("publishable", true)
        .in("city_slug", region.citySlugs as unknown as string[])
        .order("created_at", { ascending: true })
        .limit(1)
        .maybeSingle(),
    ]);
    const row = refreshRow.data as { updated_at: string } | null;
    const updated = row?.updated_at
      ? new Date(row.updated_at).toISOString().split("T")[0]
      : null;
    // Prefer the newest inspection on listed homes so a stale facilities.updated_at
    // (St. Paul still said May 2026 while visits ran through October) does not win.
    findingsDate =
      glance.newestInspection && (!updated || glance.newestInspection > updated)
        ? glance.newestInspection
        : updated;
    const firstRow2 = firstRow.data as { created_at: string } | null;
    firstPublishedAt = firstRow2?.created_at
      ? new Date(firstRow2.created_at).toISOString()
      : null;
  } else if (glance.newestInspection) {
    findingsDate = glance.newestInspection;
  }

  const faqPairs = fetchError || citationReadsFailed
    ? []
    : omitOregonCitationFaqs(region.state.code, [
        ...cityFaqExtras({ region, glance: publicGlance }),
        ...buildCityFaqs(region, {
          totalCount: listedCount,
          facilitiesWithDeficiency: orClaimsHidden ? 0 : homesWithAnyCitation,
          memoryCareCount,
          facilitiesWithSeriousFinding: orClaimsHidden ? 0 : homesWithSeriousFinding,
          unclassifiedCitations: orClaimsHidden ? 0 : unclassifiedCitations,
        }),
      ]);

  const displayCounty = !parentCounty
    ? displayCountyCrumb(region.state.code, region.slug)
    : null;
  const countyCrumb = parentCounty
    ? { name: parentCounty.name, url: canonicalFor(`/${region.state.slug}/${parentCounty.slug}`) }
    : displayCounty
      ? { name: displayCounty.name, url: displayCounty.href ?? undefined }
      : null;
  const regionJsonLd = finalizeJsonLd([
    buildBreadcrumbList([
      { name: "Home", url: canonicalFor("/") },
      { name: region.state.name, url: canonicalFor(`/${region.state.slug}`) },
      ...(countyCrumb ? [countyCrumb] : []),
      { name: region.name, url: pageUrl },
    ]),
    buildWebPageWithReviewer({
      name: pageTitle,
      url: pageUrl,
      description: pageDesc,
      datePublished: firstPublishedAt,
      dateModified: findingsDate,
    }),
    buildCollectionPageSchema({
      name: setting.collectionName(region.name),
      url: pageUrl,
      region,
      datePublished: firstPublishedAt,
      dateModified: findingsDate,
    }),
    ...(listedCount > 0
      ? [
          buildItemListSchema(
            setting.collectionName(region.name),
            pageUrl,
            itemListFacilities,
          ),
        ]
      : []),
    ...(memoryCareCount > 0 && otherLicensedHomes.length > 0
      ? [
          buildItemListSchema(
            otherLicensedSectionTitle(region.name),
            pageUrl,
            otherItemListFacilities,
          ),
        ]
      : []),
    buildFaqSchemaFromPairs(faqPairs, pageUrl),
    buildSpeakableSchema({ url: pageUrl, cssSelectors: ["#hub-lede", "#city-answer", "#hub-stats"] }),
  ]);

  // ── Additional data for content blocks ────────────────────────────────────

  // Regulator primer (CA-specific)
  const regulatorPrimer = getRegulatorPrimer(region.state.code);

  const regionStatItems: StatItem[] = omitOregonCitationStatItems(
    region.state.code,
    !isCounty
    ? cityGlanceStats(region, publicGlance, stateDataSrc)
    : region.state.code === "TX"
      ? [
          {
            n: String(listedCount),
            label: `${pluralWord(listedCount, "licensed home")} listed in ${region.name}`,
            src: "HHSC ALF directory",
          },
          {
            n: String(homesWithAnyCitation),
            label:
              "Facilities with at least one cited deficiency in the indexed LTCR inspection record on file",
            src: "HHSC LTCR",
            delta: listedCount > 0 ? `${severePct}% of listed facilities` : undefined,
          },
          ...(excludedCount > 0
            ? [
                {
                  n: String(excludedCount),
                  label:
                    EXCLUDED_HOMES_FOOTNOTE,
                  src: "Listing rules",
                },
              ]
            : []),
        ]
      : region.state.code === "PA" && isCounty
      ? [
          {
            n: String(listedCount),
            label: `${pluralWord(listedCount, "licensed home")} listed in ${region.name} County`,
            src: "PA DHS OLTL",
          },
          {
            n: paHeldCitations === 0 ? "—" : String(paWindowCitations),
            label: `PA DHS ${pluralWord(paWindowCitations, "citation")} in the last 3 years across ${region.name} facilities`,
            src: "PA DHS OLTL deficiency rows",
            delta:
              paHeldCitations === 0
                ? undefined
                : paLastCitationLabel ??
                  (totalCount > 0
                    ? `avg ${Math.round(paWindowCitations / totalCount)} per facility`
                    : undefined),
          },
          {
            n: String(paWindowSevere),
            label: "Severe findings (PA DHS severity ≥ 3) in the last 3 years",
            src: "PA DHS OLTL deficiency rows",
            delta: `avg ${paAvgSevere} per facility`,
          },
          {
            n: String(paWindowSeverity4),
            label:
              "Severity-4 findings in the last 3 years (includes substantiated abuse; not CMS Immediate Jeopardy)",
            src: "PA DHS OLTL deficiency rows",
          },
        ]
      : [
          {
            n: String(listedCount),
            label: `${listedNoun} listed in ${region.name}`,
            src: stateDataSrc,
          },
          ...(HAS_DEFICIENCY_TABLE.has(region.state.code) && !orClaimsHidden
            ? [
                {
                  n: String(homesWithAnyCitation),
                  label: findingsVocab.anyFindingLabel,
                  src: stateDataSrc,
                  delta: listedCount > 0 ? `${severePct}% of listed facilities` : undefined,
                },
              ]
            : []),
          ...(excludedCount > 0
            ? [
                {
                  n: String(excludedCount),
                  label:
                    EXCLUDED_HOMES_FOOTNOTE,
                  src: "Listing rules",
                },
              ]
            : []),
        ],
  );

  const visibleStatItems = citationReadsFailed
    ? regionStatItems.filter(
        (item) => !/citation|deficien|finding|severity|clean/i.test(`${item.n} ${item.label}`),
      )
    : regionStatItems;

  // Live, human-approved editorial body (city hubs). Falls back to the
  // hand-authored intro when no published/non-drifted row exists.
  // Hand-authored intros only. Published hub_content rows have hardcoded
  // counts that drift from the listed set (San Diego 23 vs 22).
  const cityIntro = !isCounty ? cityIntroForRegion(region.state.code, region.slug) : null;
  const countyIntroParas = isCounty ? countyIntroParasForRegion(region.state.code, region.slug) : null;

  return (
    <>
      <JsonLd objects={regionJsonLd} />
      {/* DOM reorder: <main> (H1) is first in source; GovernanceBar+SiteNav use flex order:-1 to appear visually above it. SiteNav sticky top-0 still functions since sticky is relative to the viewport scroll container, not the flex parent. */}
      <div className="flex flex-col">
        <main className="min-h-[60vh]" style={{ background: "var(--color-paper)" }}>

        {/* ── Header ── */}
        <div
          className="border-b border-clearing-rule"
          style={{
            background:
              "linear-gradient(180deg, var(--color-clearing-tint) 0%, var(--color-clearing-bg) 100%)",
          }}
        >
          <div className="mx-auto max-w-[1280px] px-4 py-12 sm:px-6 md:px-[60px]">
            {/* Breadcrumb */}
            <nav className="mb-5 flex items-center gap-1.5 font-[family-name:var(--font-sans)] text-[12px] tracking-[0.02em] text-ink-4" aria-label="Breadcrumb">
              <Link href="/" className="transition-colors hover:text-teal">Home</Link>
              <span aria-hidden>›</span>
              <Link href={`/${region.state.slug}`} className="transition-colors hover:text-teal">
                {region.state.name}
              </Link>
              {parentCounty && (
                <>
                  <span aria-hidden>›</span>
                  <Link href={`/${region.state.slug}/${parentCounty.slug}`} className="transition-colors hover:text-teal">
                    {parentCounty.name}
                  </Link>
                </>
              )}
              {!parentCounty && displayCounty && (
                <>
                  <span aria-hidden>›</span>
                  <span className="text-ink-4">{displayCounty.name}</span>
                </>
              )}
              <span aria-hidden>›</span>
              <span className="text-ink-3">{region.name}</span>
            </nav>

            <h1
              className="mb-4 font-[family-name:var(--font-display)] font-normal tracking-[-0.02em] text-ink"
              style={{ fontSize: "clamp(36px, 5vw, 56px)", lineHeight: 1.05 }}
            >
              {fetchError ? neutralTitle : cityHubH1(region, listedCount, memoryCareCount)}
            </h1>
            <p
              id="hub-lede"
              className="max-w-[50ch] font-[family-name:var(--font-sans)] text-[18px] leading-[1.5] text-ink-3 sm:text-[19px]"
            >
              {fetchError ? (
                INSPECTION_RECORDS_UNAVAILABLE
              ) : (
                cityHubLede(listedCount, memoryCareCount, reg, region.state.code)
              )}
            </p>
            {answer && !fetchError && !citationReadsFailed && (
              <div id="city-answer">
                <CityDirectAnswer q={answer.q} a={answer.a} />
              </div>
            )}
            {findingsDate && <UpdatedStamp isoDate={findingsDate} />}

            <nav
              aria-label="On this page"
              className="mt-6 flex flex-wrap gap-x-5 gap-y-2"
            >
              {!isCounty ? (
                <a
                  href="#all-homes"
                  className="font-[family-name:var(--font-sans)] text-[14px] font-semibold text-teal underline underline-offset-4"
                >
                  Compare homes
                </a>
              ) : null}
              <a
                href="#hub-stats"
                className="font-[family-name:var(--font-sans)] text-[14px] font-semibold text-teal underline underline-offset-4"
              >
                View inspection findings
              </a>
              <a
                href="#hub-faq"
                className="font-[family-name:var(--font-sans)] text-[14px] font-semibold text-teal underline underline-offset-4"
              >
                Questions
              </a>
            </nav>

            <form
              action={`/${region.state.slug}/${region.slug}/facilities`}
              className="mt-5 max-w-md"
            >
              <label className="sr-only" htmlFor="city-hub-search">
                Search homes in {region.name}
              </label>
              <input
                id="city-hub-search"
                type="search"
                name="q"
                placeholder={`Search homes in ${region.name}`}
                className="w-full rounded-[14px] border border-clearing-rule-2 bg-clearing-card px-4 py-2.5 text-sm text-ink shadow-[var(--shadow-card)] placeholder:text-muted focus:border-teal focus:ring-2 focus:ring-teal/30 focus:outline-none"
              />
            </form>

            {/* Mobile-only Browse CTA — visible in the header without scrolling */}
            <Link
              href={`/${region.state.slug}/facilities`}
              className="mt-6 flex w-full items-center justify-between rounded-xl bg-teal px-5 py-4 font-[family-name:var(--font-sans)] text-[14px] font-semibold tracking-[0.02em] text-paper no-underline md:hidden"
            >
              <span>Browse {region.state.name} facilities</span>
              <span aria-hidden>→</span>
            </Link>
            {cityIntro ? (
              <p className="mt-6 text-[17px] leading-relaxed text-ink-2 max-w-[62ch]">
                {cityIntro}
              </p>
            ) : null}
            {glance.ccrcCount > 0 && (
              <p className="mt-4 max-w-[62ch] font-[family-name:var(--font-sans)] text-[14px] leading-relaxed text-ink-3">
                Licensed-bed totals include {glance.ccrcCount} continuing-care campus
                {glance.ccrcCount === 1 ? "" : "es"} whose published capacity is campus-wide, not
                dementia-care beds only.
              </p>
            )}
          </div>
        </div>

        {/* ── Stats / Findings ── */}
        <div className="border-b border-clearing-rule" style={{ background: "var(--color-paper-2)" }}>
          <div className="mx-auto max-w-[1280px] px-4 sm:px-6 md:px-[60px] py-14">
            {totalCount > 0 ? (
              <>
                {citationReadsFailed ? (
                  <p className="mb-6 text-[16px] leading-relaxed text-ink-2">
                    {INSPECTION_RECORDS_UNAVAILABLE}
                  </p>
                ) : null}
                {!citationReadsFailed && HAS_DEFICIENCY_TABLE.has(region.state.code) && (
                  <>
                    <div className="mb-3 inline-block font-[family-name:var(--font-sans)] text-[13px] font-semibold uppercase tracking-[0.14em] text-teal">
                      § Findings
                    </div>
                    <p className="font-[family-name:var(--font-display)] text-[22px] leading-[1.3] text-ink mb-4">
                      {region.state.code === "TX" ? (
                        <>
                          Of the{" "}
                          <strong className="font-normal text-rust">{listedCount}</strong>{" "}
                          {listedNoun} indexed in {region.name}
                          {homesWithAnyCitation > 0 ? (
                            <>
                              ,{" "}
                              <strong className="font-normal text-rust">{homesWithAnyCitation}</strong>{" "}
                              ({severePct}%) have at least one cited deficiency in the inspection data on
                              file
                            </>
                          ) : null}
                          . Texas ALF license Type A/B/C is a <em>capacity</em> class on the
                          license — not the same as California&rsquo;s Type-A/Type-B{" "}
                          <em>deficiency</em> labels.
                        </>
                      ) : region.state.code === "CO" ? (
                        <>
                          {coloradoFindingsChunks({
                            listedCount,
                            cityName: region.name,
                            homesWithSeriousFinding,
                            unclassifiedCitations,
                          }).map((chunk, index) =>
                            chunk.emphasis ? (
                              <strong key={index} className="font-normal text-rust">
                                {chunk.text}
                              </strong>
                            ) : (
                              <span key={index}>{chunk.text}</span>
                            ),
                          )}
                        </>
                      ) : (
                        <>
                          Of the{" "}
                          <strong className="font-normal text-rust">{listedCount}</strong>{" "}
                          {listedNoun} indexed in {region.name}
                          {homesWithAnyCitation > 0 && !orClaimsHidden ? (
                            <>
                              ,{" "}
                              <strong className="font-normal text-rust">{homesWithAnyCitation}</strong>{" "}
                              ({severePct}%) have a {findingsVocab.findingPhrase} on file
                            </>
                          ) : null}
                          .
                        </>
                      )}
                    </p>
                    {findingsDate && (
                      <DataFootnote
                        source={findingsVocab.source}
                        refreshed={findingsDate}
                        note={findingsVocab.note}
                      />
                    )}
                  </>
                )}

                <div id="hub-stats" className="mt-10">
                  <StatBlock stats={visibleStatItems} />
                </div>
              </>
            ) : fetchError ? (
              <p className="text-[16px] leading-relaxed text-ink-2">{INSPECTION_RECORDS_UNAVAILABLE}</p>
            ) : (
              <p className="text-ink-3 italic">No facilities indexed yet for this region.</p>
            )}
          </div>
        </div>

        {/* County figures, then the full list. */}
        {!fetchError && totalCount > 0 && (
          <>
            {/* Hub differentiation block — unique-per-city computed stats */}
            {hubStats && !citationReadsFailed && (
              <HubDifferentiators
                stats={hubStats}
                regionName={region.name}
                stateSlug={region.state.slug}
                stateName={region.state.name}
                inspectionsLast12={glance.inspectionsLast12}
                newestInspection={glance.newestInspection}
              />
            )}

            {region.state.code === "PA" && isCounty && paMostCitedShown.length > 0 && (
              <div className="mx-auto mt-10 max-w-[1280px] px-4 pb-10 sm:px-6 md:px-[60px]">
                <p className="mb-4 font-[family-name:var(--font-sans)] text-[12px] font-semibold uppercase tracking-[0.1em] text-ink-4">
                  Severe findings in the last 3 years · {region.name} County · PA DHS
                </p>
                <ol className="space-y-2">
                  {paMostCitedShown.map((f, i) => (
                    <li key={f.id} className="flex items-center gap-3 rounded-[14px] border border-clearing-rule-2 bg-clearing-card px-3 py-2.5 text-[14px] shadow-[var(--shadow-card)]">
                      <span className="w-8 shrink-0 text-right font-[family-name:var(--font-sans)] text-[12px] text-ink-4">
                        {paMostCitedShown.filter((row) => row.windowSerious === f.windowSerious).length > 1
                          ? `Tied ${paSeriousPositions[i]}`
                          : `${paSeriousPositions[i]}.`}
                      </span>
                      <Link
                        href={`/${region.state.slug}/${f.city_slug}/${f.slug}`}
                        className="truncate text-ink underline underline-offset-2 hover:text-teal"
                      >
                        {f.name}
                      </Link>
                      <span className="shrink-0 font-[family-name:var(--font-sans)] text-[12px] font-semibold text-teal">
                        {f.windowSerious} severe in the last 3 years
                      </span>
                    </li>
                  ))}
                </ol>
              </div>
            )}
          </>
        )}

        {/* ── Facility list ── */}
        {!fetchError && totalCount > 0 && (
          <div className="mx-auto max-w-[1280px] px-4 sm:px-6 md:px-[60px] py-14">
            <SectionHead
              label={isCounty ? `§ ${region.name} — Facilities` : "§ Facilities"}
              title={
                <>
                  {setting.h1Topic} in {region.name}, <em>starting with the fullest public records.</em>
                </>
              }
            />
            <aside className="mb-6 font-[family-name:var(--font-sans)] text-[13px] text-ink-3">
              This first set starts with the homes that have the most inspection history.
              {smallSectionCount > 0
                ? " Homes with 6 or fewer residents are in the Small homes section."
                : ""}{" "}
              {!isCounty ? (
                <a
                  href="#all-homes"
                  className="font-semibold text-teal underline underline-offset-4"
                >
                  Browse all {pluralize(listedCount, "facility", "facilities")} in {region.name}
                </a>
              ) : (
                <span>
                  {pluralize(listedCount, "home")} in {region.name}
                </span>
              )}
              .{" "}
              <Link href="/methodology" className="text-teal underline underline-offset-4">
                See methodology
              </Link>
              .
            </aside>
            {citationReadsFailed ? (
              <p className="mb-6 text-[16px] leading-relaxed text-ink-2">
                {INSPECTION_RECORDS_UNAVAILABLE}
              </p>
            ) : null}
            <FacilityListClient
              facilities={hubPreview}
              stateSlug={region.state.slug}
              regionName={region.name}
              hiddenSmallCount={0}
              initialShowSmall={hubRank.onlySmallHomes}
              smallHomesSection
              citationCountsUnavailable={citationReadsFailed}
            />
          </div>
        )}

        {/* ── Medi-Cal Assisted Living Waiver homes (CA): count, up to 10, link to the full list ── */}
        {alwHub && alwHub.count > 0 && alwHubOn && (
          <div id="waiver-homes" className="mx-auto max-w-[1280px] px-4 pb-14 sm:px-6 md:px-[60px]">
            <p className="mb-2 font-[family-name:var(--font-sans)] text-[12px] font-semibold uppercase tracking-[0.1em] text-ink-4">
              Medi-Cal Assisted Living Waiver · {region.name} · DHCS
            </p>
            <p className="mb-4 max-w-[72ch] text-[15px] leading-relaxed text-ink-2">
              {alwHub.count} {alwHub.count === 1 ? "home" : "homes"} in {region.name}{" "}
              {alwHub.count === 1 ? "is" : "are"} on DHCS&apos;s Assisted Living Waiver list.{" "}
              {CA_ALW_PAYS_NOTE}
            </p>
            <ul className="space-y-2">
              {alwHub.shown.map((f) => (
                <li
                  key={f.id}
                  className="flex items-center gap-3 rounded-[14px] border border-clearing-rule-2 bg-clearing-card px-3 py-2.5 text-[14px] shadow-[var(--shadow-card)]"
                >
                  <Link
                    href={`/${region.state.slug}/${f.city_slug}/${f.slug}`}
                    className="truncate text-ink underline underline-offset-2 hover:text-teal"
                  >
                    {hubDisplayName(f)}
                  </Link>
                  {f.city ? (
                    <span className="shrink-0 font-[family-name:var(--font-sans)] text-[12px] text-ink-4">{f.city}</span>
                  ) : null}
                </li>
              ))}
            </ul>
            <Link
              href={CA_ALW_LIST_HREF}
              className="mt-4 inline-block text-[14px] font-semibold text-teal underline underline-offset-4"
            >
              See every California waiver home, by county
            </Link>
            <DataFootnote
              source={`DHCS Assisted Living Waiver participating facilities, list dated ${alwHubOn} · matched by name and address`}
            />
          </div>
        )}

        {!fetchError && !citationReadsFailed && !isCounty && (
          <RecentSeriousCitations
            homes={recentSerious}
            stateSlug={region.state.slug}
            regionName={region.name}
          />
        )}

        {/* ── Newest cited visits — city pages only ── */}
        {!fetchError && !citationReadsFailed && !isCounty && (
          <RecentInspectionReports
            reports={recentReports}
            stateSlug={region.state.slug}
            regionName={region.name}
            agency={reg}
          />
        )}

        {/* ── Every home, A to Z — city pages only; counties link to their cities ── */}
        {!fetchError && !isCounty && (
          <CityHomeIndex
            homes={listedHomes}
            stateSlug={region.state.slug}
            regionName={region.name}
          />
        )}

        {/* ── County editorial intro — below grid for UX; preserved for AEO/GEO ── */}
        {isCounty && countyIntroParas && countyIntroParas.length > 0 && (
          <div className="border-b border-clearing-rule" style={{ background: "var(--color-paper-2)" }}>
            <div className="mx-auto max-w-[1280px] px-4 sm:px-6 md:px-[60px] py-10">
              <p className="mb-5 inline-block font-[family-name:var(--font-sans)] text-[13px] font-semibold uppercase tracking-[0.14em] text-teal">
                About {region.name}
              </p>
              <div className="space-y-4 max-w-[72ch]">
                <p className="text-[17px] leading-[1.65] text-ink-2">{countyIntroParas[0]}</p>
              </div>
              {countyIntroParas.length > 1 && (
                <details className="mt-4">
                  <summary className="cursor-pointer text-[14px] text-teal hover:underline select-none list-none [&::-webkit-details-marker]:hidden">
                    Read more ↓
                  </summary>
                  <div className="mt-4 space-y-4 max-w-[72ch]">
                    {countyIntroParas.slice(1).map((para, i) => (
                      <p key={i} className="text-[17px] leading-[1.65] text-ink-2">
                        {para}
                      </p>
                    ))}
                  </div>
                </details>
              )}
            </div>
          </div>
        )}

        {/* ── Regulator primer (all city + county pages, all states) ── */}
        <div className="border-b border-clearing-rule" style={{ background: "var(--color-paper)" }}>
          <div className="mx-auto max-w-[1280px] px-4 sm:px-6 md:px-[60px] py-14">
            <SectionHead
              label="How these homes are regulated"
              title={<>The public record behind <em>every profile.</em></>}
            />
            <div
              className="text-[16px] leading-[1.7] text-ink-2 max-w-[72ch]"
              dangerouslySetInnerHTML={{ __html: regulatorPrimer }}
            />
          </div>
        </div>

        {/* ── Cost band placeholder (city pages only) ── */}
        {!isCounty && (
          <div className="border-b border-clearing-rule" style={{ background: "var(--color-paper-2)" }}>
            <div className="mx-auto max-w-[1280px] px-4 sm:px-6 md:px-[60px] py-14">
              <SectionHead
                label="Cost"
                title={<>What listed prices look like <em>in this city.</em></>}
              />
              <p className="text-[16px] leading-[1.7] text-ink-2 max-w-[60ch]">
                {region.state.code === "CO" ? (
                  <>
                    CDPHE does not publish a monthly rate for assisted living in {region.name}.
                    The price on a tour is the home&apos;s quote. A nursing home is priced under a different program.
                  </>
                ) : cityCost ? (
                  <>
                    Homes in {region.name} that list a price mostly fall between{" "}
                    <strong className="font-semibold">
                      {formatCurrency(cityCost.band.low)}&ndash;{formatCurrency(cityCost.band.high)}
                    </strong>{" "}
                    a month. That is the middle half of {cityCost.homes} homes with a listed price. A listed
                    price is not a quote, so ask each home for its current rate.{" "}
                    <Link href="/methodology" className="text-teal underline underline-offset-4">
                      how we source data
                    </Link>
                    .
                  </>
                ) : (
                  <>
                    Median monthly cost in {region.name} ranges from approximately{" "}
                    <strong className="font-semibold">{formatCostRange(region.state.code, "city")}</strong>{" "}
                    based on regional benchmarks.{" "}
                    {region.state.code === "CA" ? (
                      <>
                        For statewide ranges, financing options, and hidden fees, read{" "}
                        <Link href="/california/cost-guide" className="text-teal underline underline-offset-4">
                          What memory care costs in California
                        </Link>
                        . Methodology for future verified city medians:{" "}
                      </>
                    ) : (
                      <>For how we separate pricing estimates from inspection-derived facts, see </>
                    )}
                    <Link href="/methodology" className="text-teal underline underline-offset-4">
                      how we source data
                    </Link>
                    .
                  </>
                )}
              </p>
              <DataFootnote
                source={
                  region.state.code === "CO"
                    ? "CDPHE does not publish assisted-living rates"
                    : cityCost
                      ? "Listed prices on Caring.com and SeniorAdvisor"
                      : `Regional estimate · ${getStateCostBand(region.state.code).source}`
                }
                note="Facility-specific quotes required before signing"
              />
            </div>
          </div>
        )}

        {/* ── Eligibility section (all regions, state-specific Medicaid/waiver content) ── */}
        {!fetchError && (
          <HubEligibility stateCode={region.state.code} regionName={region.name} />
        )}

        {!isCounty && !fetchError && (() => {
          const areas = areasServedFor(region.state.code, region.slug);
          return areas ? (
            <CityAreasServed spec={areas} zips={listedHomes.map((h) => h.zip)} />
          ) : null;
        })()}

        {!isCounty && !fetchError && localHelp && <CityLocalHelp help={localHelp} />}

        {!fetchError && (
          <CityRelatedGuides stateCode={region.state.code} stateName={region.state.name} />
        )}

        {/* ── FAQ: county after stats block; city after cost band ── */}
        {!fetchError && (
          <HubFaqSection regionName={region.name} faqPairs={faqPairs} />
        )}

        {/* ── Error state ── */}
        {fetchError && (
          <div className="mx-auto max-w-[1280px] px-4 sm:px-6 md:px-[60px] py-8">
            <p className="text-[16px] leading-relaxed text-ink-2">{INSPECTION_RECORDS_UNAVAILABLE}</p>
          </div>
        )}

        {/* ── County citation spotlight (Type-A in last 12 months, CA counties only) ── */}
        {isCounty &&
          !fetchError &&
          !citationReadsFailed &&
          countyTrendRows.length > 0 &&
          region.state.code === "CA" && (
            <section className="border-b border-clearing-rule" style={{ background: "var(--color-paper)" }}>
              <div className="mx-auto max-w-[1280px] px-4 sm:px-6 md:px-[60px] py-14">
                <div className="mb-3 inline-block font-[family-name:var(--font-sans)] text-[13px] font-semibold uppercase tracking-[0.14em] text-teal">
                  § Recent findings
                </div>
                <h2 className="font-[family-name:var(--font-display)] text-[26px] sm:text-[32px] font-normal leading-[1.1] tracking-[-0.01em] text-ink m-0 mb-3">
                  Type-A citations in the last 12 months
                </h2>
                <p className="text-[15px] leading-[1.7] text-ink-2 mb-4 max-w-[72ch]">
                  In the last 12 months,{" "}
                  <strong>{countyTrendRows.length}</strong>{" "}
                  {countyTrendRows.length === 1 ? "facility" : "facilities"} in {region.name}{" "}
                  had at least one Type-A citation — the most serious deficiency class under
                  California Health &amp; Safety Code §1569. The full record for each facility
                  is published on{" "}
                  <a
                    href="https://www.ccld.dss.ca.gov/carefacilitysearch/"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-teal underline underline-offset-4"
                  >
                    CDSS Community Care Licensing
                  </a>
                  .
                </p>
                <p className="text-[15px] text-ink-2 max-w-[72ch] leading-relaxed mb-8">
                  Facilities below had at least one Type A deficiency tied to an inspection dated in the rolling year — sourced from published CDSS deficiency records. Immediate Jeopardy is a CMS term and is not used for a CDSS Type A citation.
                </p>
                <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 list-none m-0 p-0">
                  {countyTrendRows.slice(0, 12).map((row) => (
                    <li key={row.id}>
                      <Link
                        href={`/${region.state.slug}/${row.city_slug}/${row.slug}`}
                        className="flex min-w-0 flex-col gap-1 rounded-[16px] border border-clearing-rule-2 bg-clearing-card px-4 py-3 no-underline shadow-[var(--shadow-card)] transition-colors hover:border-teal/40"
                      >
                        <span className="font-[family-name:var(--font-display)] text-[17px] leading-snug text-ink">
                          {row.name}
                        </span>
                        <span className="font-[family-name:var(--font-sans)] text-[12px] font-medium uppercase tracking-[0.06em] text-ink-3">
                          {row.typeACount} Type-A finding{row.typeACount !== 1 ? "s" : ""} (indexed window)
                        </span>
                      </Link>
                    </li>
                  ))}
                </ul>
                {countyTrendRows.length > 12 && (
                  <p className="mt-6 text-sm text-ink-3">
                    Showing 12 of {countyTrendRows.length} facilities with Type-A findings in this window.
                  </p>
                )}
              </div>
            </section>
          )}

        {!isCounty && !fetchError && totalCount > 0 && (
          <SiblingCityHubLinks
            stateSlug={region.state.slug}
            stateCode={region.state.code}
            stateName={region.state.name}
            currentCitySlug={region.slug}
            preferredNearby={nearbyHubsFor(region.state.code, region.slug)}
          />
        )}

        </main>
        <div className="-order-1">
          <GovernanceBar scope={region.state.code} />
          <SiteNav countStateCode={region.state.code} badge={region.state.name} ctaHref={`/${region.state.slug}/facilities`} ctaLabel={`Browse ${region.state.name} facilities`} stateNavHref={`/${region.state.slug}`} />
          {region.state.code !== "CO" && (
            <AreaWatchModal areaName={region.name} areaSlug={region.slug} stateCode={region.state.code} source="city_modal" />
          )}
        </div>
      </div>
      <SiteFooter />
    </>
  );
}
