import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { loadCityHubSource, type CityHubSource } from "@/lib/city-hub/loadCityHubSource";
import { summarizeCityHubSource } from "@/lib/regionsHubCount";
import { hubFacilityCounts, toHubListFacility } from "@/lib/city-hub/hubListFacility";
import {
  isMemoryCareListHome,
  memoryCareListEnabled,
  memoryCareListPageExists,
  memoryCareListPath,
} from "@/lib/city-hub/memoryCareList";
import {
  memoryCareListH1,
  memoryCareListLede,
  memoryCareListMetaDescription,
  memoryCareListTitle,
} from "@/lib/city-hub/copy";
import { careSettingCopy } from "@/lib/city-hub/careSetting";
import { parentCountyForCity } from "@/lib/regions";
import { canonicalFor } from "@/lib/seo/canonical";
import { REGULATOR_ABBR } from "@/lib/seo/meta";
import {
  buildBreadcrumbList,
  buildCollectionPageSchema,
  buildItemListSchema,
  buildWebPageWithReviewer,
} from "@/lib/seo/schema";
import { finalizeJsonLd } from "@/lib/quality/gate";
import { orHomeWithholdsCitationClaims } from "@/lib/facility/orHold";
import { displayCityName } from "@/lib/resolveListingRegion";
import { MemoryCareListView, type MemoryCareCrumb } from "@/components/city-hub/MemoryCareListView";
import type { ListFacility } from "@/components/facility/FacilityListClient";

// Same caching shape as the city hub: ISR, nothing built ahead of time.
export const revalidate = 604800;
export const maxDuration = 60;
export const dynamicParams = true;
export function generateStaticParams(): Array<{ state: string; city: string }> {
  return [];
}

type PageProps = {
  params: Promise<{ state: string; city: string }>;
};

type ReadySource = Extract<CityHubSource, { status: "ready" }>;

type MemoryCareListData = {
  source: ReadySource;
  facilities: ListFacility[];
  /** Null when citation rows failed. The lede then leaves the citation sentence out. */
  withCitation: number | null;
  citationReadsFailed: boolean;
  findingsDate: string | null;
  firstPublishedAt: string | null;
};

/**
 * The homes on a place's memory care page: the hub's own memory care group
 * (same ids as "including N with memory care"), narrowed to homes whose
 * record serves memory care. 404 when the state is not launched or the
 * place has fewer than the minimum. A failed read throws instead of
 * rendering an empty or short list.
 */
async function loadMemoryCareList(stateSlug: string, regionSlug: string): Promise<MemoryCareListData> {
  const source = await loadCityHubSource(stateSlug, regionSlug);
  if (source.status === "not_found") {
    if (source.degraded) await connection();
    notFound();
  }
  if (source.status !== "ready") {
    await connection();
    throw new Error("Memory care list: Supabase is not configured.");
  }
  if (!memoryCareListEnabled(source.region.state.code)) notFound();

  const summary = summarizeCityHubSource(source);
  if (summary.fetchError) {
    await connection();
    throw new Error(`Memory care list: facility read failed for ${stateSlug}/${regionSlug}.`);
  }
  if (source.degraded && !source.servedStale) await connection();

  const stateCode = source.region.state.code;
  const ids = new Set(summary.memoryCareIds);
  const rows = source.facilitiesPageOrder.filter(
    (row) => ids.has(row.id) && isMemoryCareListHome(source.region.state.slug, row),
  );
  if (!memoryCareListPageExists(stateCode, rows.length)) notFound();

  const citationReadsFailed =
    !source.servedStale && (source.inspectionError != null || source.deficiencyError != null);
  const cutoff = new Date();
  cutoff.setFullYear(cutoff.getFullYear() - 3);
  const counts = hubFacilityCounts(
    stateCode,
    source.inspections,
    source.deficiencies,
    cutoff.toISOString().split("T")[0],
  );
  const facilities = rows.map((row) => {
    const card = toHubListFacility(row, stateCode, counts);
    return { ...card, city: card.city ?? displayCityName(card.city, card.city_slug) };
  });
  // Oregon citation claims are withheld site-wide (orHold); the lede then has
  // no citation sentence, the same as a failed read.
  const withCitation =
    citationReadsFailed || orHomeWithholdsCitationClaims({ state: stateCode })
      ? null
      : facilities.filter((f) => f.total_citations > 0).length;

  return {
    source,
    facilities,
    withCitation,
    citationReadsFailed,
    findingsDate: summary.findingsDate,
    firstPublishedAt: summary.firstPublishedAt,
  };
}

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const { state: stateSlug, city: regionSlug } = await params;
  const data = await loadMemoryCareList(stateSlug, regionSlug);
  const region = data.source.region;
  const reg = REGULATOR_ABBR[region.state.code] ?? "state";
  const n = data.facilities.length;
  const title = memoryCareListTitle(region.name, region.state.code, n);
  const description = memoryCareListMetaDescription({
    placeName: region.name,
    n,
    regulatorAbbr: reg,
    withCitation: data.withCitation,
  });
  const canonical = canonicalFor(memoryCareListPath(region.state.slug, region.slug));
  return {
    title,
    description,
    alternates: { canonical },
    openGraph: {
      title,
      description,
      url: canonical,
      type: "website",
      images: [{ url: "/og-default.png", width: 1200, height: 630, alt: "StarlynnCare" }],
    },
    twitter: { card: "summary_large_image", title, description, images: ["/og-default.png"] },
  };
}

export default async function PlaceMemoryCarePage({ params }: PageProps) {
  const { state: stateSlug, city: regionSlug } = await params;
  const data = await loadMemoryCareList(stateSlug, regionSlug);
  const region = data.source.region;
  const reg = REGULATOR_ABBR[region.state.code] ?? "state";
  const n = data.facilities.length;
  const hubPath = `/${region.state.slug}/${region.slug}`;
  const pagePath = memoryCareListPath(region.state.slug, region.slug);
  const pageUrl = canonicalFor(pagePath);
  const listedOnHub = summarizeCityHubSource(data.source).indexableFacilityCount;

  const parentCounty =
    region.kind === "city" ? parentCountyForCity(region.state.code, region.slug) : null;
  const crumbs: MemoryCareCrumb[] = [
    { name: "Home", href: "/" },
    { name: region.state.name, href: `/${region.state.slug}` },
    ...(parentCounty ? [{ name: parentCounty.name, href: `/${region.state.slug}/${parentCounty.slug}` }] : []),
    { name: region.name, href: hubPath },
    { name: "Memory care" },
  ];

  const title = memoryCareListTitle(region.name, region.state.code, n);
  const lede = memoryCareListLede({
    placeName: region.name,
    n,
    regulatorAbbr: reg,
    withCitation: data.withCitation,
  });
  const collectionName = `Memory care in ${region.name}`;
  const jsonLd = finalizeJsonLd([
    buildBreadcrumbList(
      crumbs.map((c) => ({ name: c.name, url: c.href ? canonicalFor(c.href) : pageUrl })),
    ),
    buildWebPageWithReviewer({
      name: title,
      url: pageUrl,
      description: lede,
      datePublished: data.firstPublishedAt,
      dateModified: data.findingsDate,
    }),
    buildCollectionPageSchema({
      name: collectionName,
      url: pageUrl,
      region,
      datePublished: data.firstPublishedAt,
      dateModified: data.findingsDate,
    }),
    buildItemListSchema(
      collectionName,
      pageUrl,
      data.facilities.map((f) => ({
        name: f.name,
        url: canonicalFor(`/${region.state.slug}/${f.city_slug}/${f.slug}`),
        facilityId: f.id,
        street: f.street,
        city: f.city,
        postalCode: f.zip,
        addressRegion: region.state.name,
      })),
    ),
  ]);

  return (
    <MemoryCareListView
      jsonLd={jsonLd}
      stateCode={region.state.code}
      stateSlug={region.state.slug}
      stateName={region.state.name}
      placeName={region.name}
      crumbs={crumbs}
      h1={memoryCareListH1(region.name, n)}
      lede={lede}
      regulatorAbbr={reg}
      facilities={data.facilities}
      allHomesHref={hubPath}
      allHomesLabel={`All ${listedOnHub} ${careSettingCopy(region.state.code).hubNoun} in ${region.name}`}
      citationCountsUnavailable={data.citationReadsFailed}
      updatedIsoDate={data.findingsDate}
    />
  );
}
