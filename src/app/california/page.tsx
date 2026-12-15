import type { Metadata } from "next";
import { GovernanceBar } from "@/components/site/GovernanceBar";
import { SiteNav } from "@/components/site/SiteNav";
import { SiteFooter } from "@/components/site/SiteFooter";
import { JsonLd } from "@/components/seo/JsonLd";
import { canonicalFor } from "@/lib/seo/canonical";
import {
  buildBreadcrumbList,
  buildFaqSchemaFromPairs,
  buildStateHubCollectionPage,
  buildWebPageWithReviewer,
} from "@/lib/seo/schema";
import { stateFromSlug } from "@/lib/states";
import {
  SampleFacilityRotationProvider,
} from "@/components/home/SampleFacilityRotation";
import { loadStateHubData } from "@/lib/data/stateHub";
import { careSettingCopy } from "@/lib/city-hub/careSetting";
import { loadStateMemoryCareCounts } from "@/lib/city-hub/memoryCareCounts";
import { memoryCareListPageExists, memoryCareListPath } from "@/lib/city-hub/memoryCareList";
import { caStateConfig } from "@/lib/stateHubConfigs/ca";
import { StateHubSections } from "@/components/state-hub/StateHubSections";
import { MobileStateHubView } from "@/components/mobile/MobileStateHubView";
import { MobileStickyCtaBar } from "@/components/mobile/MobileStickyCtaBar";

export const revalidate = 3600;

const pageCanonical = canonicalFor("/california");
const PAGE_TITLE = "California Care Home Inspection Reports | CDSS Lookup";
const PAGE_DESC =
  "CDSS inspection records and citations for California's licensed care homes, with memory care labeled where the state file supports it. Refreshed weekly.";

export const metadata: Metadata = {
  title: PAGE_TITLE,
  description: PAGE_DESC,
  alternates: { canonical: pageCanonical },
  openGraph: {
    title: PAGE_TITLE,
    description: PAGE_DESC,
    url: pageCanonical,
    type: "website",
    images: [{ url: "/og-default.png", width: 1200, height: 630, alt: "StarlynnCare" }],
  },
  twitter: {
    card: "summary_large_image",
    title: PAGE_TITLE,
    description: PAGE_DESC,
    images: ["/og-default.png"],
  },
};

export default async function CaliforniaHubPage() {
  const data = await loadStateHubData("CA");
  const state = stateFromSlug("california")!;
  const memoryCareCounts = await loadStateMemoryCareCounts("CA");
  const memoryCareLink =
    memoryCareCounts && memoryCareListPageExists("CA", memoryCareCounts.memoryCare)
      ? { count: memoryCareCounts.memoryCare, href: memoryCareListPath("california") }
      : null;

  const stateJsonLd = [
    buildBreadcrumbList([
      { name: "Home", url: canonicalFor("/") },
      { name: careSettingCopy("CA").collectionName(state.name), url: pageCanonical },
    ]),
    buildWebPageWithReviewer({
      name: PAGE_TITLE,
      url: pageCanonical,
      description: PAGE_DESC,
      datePublished: data.stats.firstPublishedAt,
      dateModified: data.stats.lastRefreshed,
    }),
    buildStateHubCollectionPage({
      name: careSettingCopy("CA").collectionName(state.name),
      url: pageCanonical,
      state,
      datePublished: data.stats.firstPublishedAt,
      dateModified: data.stats.lastRefreshed,
    }),
    buildFaqSchemaFromPairs(caStateConfig.faqs.map((f) => ({ q: f.q, a: f.a })), pageCanonical),
  ];

  return (
    <>
      <JsonLd objects={stateJsonLd} />

      <SampleFacilityRotationProvider facilities={data.gradeCardFacilities}>
        <div className="m-app md:hidden">
          <MobileStateHubView data={data} config={caStateConfig} memoryCareLink={memoryCareLink} />
        </div>
        <MobileStickyCtaBar />

        <div className="hidden md:block">
          <GovernanceBar scope="CA" />
          <SiteNav countStateCode="CA" badge="California" ctaHref="/california/facilities" ctaLabel="Browse California facilities" hideStateLink />

          <main>
            <StateHubSections data={data} config={caStateConfig} memoryCareLink={memoryCareLink} />
          </main>

          <SiteFooter />
        </div>
      </SampleFacilityRotationProvider>
    </>
  );
}
