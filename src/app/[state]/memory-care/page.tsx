import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { stateFromSlug } from "@/lib/states";
import { loadStateFacilitiesBrowse } from "@/lib/facility/loadStateFacilitiesBrowse";
import {
  isMemoryCareListHome,
  memoryCareListEnabled,
  memoryCareListPageExists,
  memoryCareListPath,
} from "@/lib/city-hub/memoryCareList";
import { memoryCareListH1, memoryCareListLede, memoryCareListMetaDescription } from "@/lib/city-hub/copy";
import { careSettingCopy } from "@/lib/city-hub/careSetting";
import { canonicalFor } from "@/lib/seo/canonical";
import { buildStateMemoryCareTitle, REGULATOR_ABBR } from "@/lib/seo/meta";
import {
  buildBreadcrumbList,
  buildItemListSchema,
  buildStateHubCollectionPage,
  buildWebPageWithReviewer,
} from "@/lib/seo/schema";
import { stateFacilitiesRobots } from "@/lib/facility/recordAvailability";
import { orHomeWithholdsCitationClaims } from "@/lib/facility/orHold";
import { MemoryCareListView, type MemoryCareCrumb } from "@/components/city-hub/MemoryCareListView";

// Same caching as /{state}/facilities, which loads the same list.
export const revalidate = 21600;
export const maxDuration = 60;

type PageProps = {
  params: Promise<{ state: string }>;
};

/**
 * Every published home in the state whose record serves memory care. 404
 * when the state is not launched or has fewer than the minimum. A failed
 * read with no last good list throws: a short list must never pass as whole.
 */
async function loadStateMemoryCareList(stateSlug: string) {
  const state = stateFromSlug(stateSlug);
  if (!state || !memoryCareListEnabled(state.code)) notFound();
  const browse = await loadStateFacilitiesBrowse(state.code);
  if (browse.fetchError) {
    await connection();
    throw new Error(`State memory care list: facility read failed for ${state.code}.`);
  }
  if (browse.skipStore) await connection();
  const facilities = browse.facilities.filter((f) => isMemoryCareListHome(state.slug, f));
  if (!memoryCareListPageExists(state.code, facilities.length)) notFound();
  // Oregon citation claims are withheld site-wide (orHold); no citation sentence.
  const withCitation =
    browse.citationCountsUnavailable || orHomeWithholdsCitationClaims({ state: state.code })
      ? null
      : facilities.filter((f) => f.total_citations > 0).length;
  return { state, browse, facilities, withCitation };
}

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const { state: stateSlug } = await params;
  const { state, browse, facilities, withCitation } = await loadStateMemoryCareList(stateSlug);
  const reg = REGULATOR_ABBR[state.code] ?? "state";
  const title = buildStateMemoryCareTitle(state.name, reg);
  const description = memoryCareListMetaDescription({
    placeName: state.name,
    n: facilities.length,
    regulatorAbbr: reg,
    withCitation,
  });
  const canonical = canonicalFor(memoryCareListPath(state.slug));
  const robots = stateFacilitiesRobots(browse.skipStore);
  return {
    title,
    description,
    alternates: { canonical },
    ...(robots ? { robots } : {}),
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

export default async function StateMemoryCarePage({ params }: PageProps) {
  const { state: stateSlug } = await params;
  const { state, browse, facilities, withCitation } = await loadStateMemoryCareList(stateSlug);
  const reg = REGULATOR_ABBR[state.code] ?? "state";
  const n = facilities.length;
  const pageUrl = canonicalFor(memoryCareListPath(state.slug));
  const title = buildStateMemoryCareTitle(state.name, reg);
  const lede = memoryCareListLede({ placeName: state.name, n, regulatorAbbr: reg, withCitation });
  const crumbs: MemoryCareCrumb[] = [
    { name: "Home", href: "/" },
    { name: state.name, href: `/${state.slug}` },
    { name: "Memory care" },
  ];
  const collectionName = `Memory care in ${state.name}`;
  const jsonLd = [
    buildBreadcrumbList(crumbs.map((c) => ({ name: c.name, url: c.href ? canonicalFor(c.href) : pageUrl }))),
    buildWebPageWithReviewer({ name: title, url: pageUrl, description: lede }),
    buildStateHubCollectionPage({ name: collectionName, url: pageUrl, state }),
    // ItemList capped at 50, the same cap as /{state}/facilities.
    buildItemListSchema(
      collectionName,
      pageUrl,
      facilities.slice(0, 50).map((f) => ({
        name: f.name,
        url: canonicalFor(`/${state.slug}/${f.city_slug}/${f.slug}`),
        facilityId: f.id,
        street: f.street,
        city: f.city,
        postalCode: f.zip,
        addressRegion: state.name,
      })),
    ),
  ];

  return (
    <MemoryCareListView
      jsonLd={jsonLd}
      stateCode={state.code}
      stateSlug={state.slug}
      stateName={state.name}
      placeName={state.name}
      crumbs={crumbs}
      h1={memoryCareListH1(state.name, n)}
      lede={lede}
      regulatorAbbr={reg}
      facilities={facilities}
      allHomesHref={`/${state.slug}/facilities`}
      allHomesLabel={`All ${browse.facilities.length} ${careSettingCopy(state.code).hubNoun} in ${state.name}`}
      citationCountsUnavailable={browse.citationCountsUnavailable}
    />
  );
}
