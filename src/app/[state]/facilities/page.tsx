import type { Metadata } from "next";
import { notFound, permanentRedirect } from "next/navigation";
import { connection } from "next/server";
import { GovernanceBar } from "@/components/site/GovernanceBar";
import { SiteNav } from "@/components/site/SiteNav";
import { SiteFooter } from "@/components/site/SiteFooter";
import { JsonLd } from "@/components/seo/JsonLd";
import { canonicalFor } from "@/lib/seo/canonical";
import { buildBreadcrumbList, buildItemListSchema, buildStateHubCollectionPage, buildWebPageWithReviewer } from "@/lib/seo/schema";
import { stateFromSlug } from "@/lib/states";
import { FacilityListClient } from "@/components/facility/FacilityListClient";
import { loadStateFacilitiesBrowse } from "@/lib/facility/loadStateFacilitiesBrowse";
import { clipMetaDescription, REGULATOR_ABBR } from "@/lib/seo/meta";
import { careSettingCopy } from "@/lib/city-hub/careSetting";
import { stateBrowseHubPath, stateBrowseIsFiltered } from "@/lib/seo/stateBrowse";
import type { SearchParamValue } from "@/lib/seo/searchParam";

// searchParams is a request-time API in Next 16, so this page renders dynamically.
// The statewide facility list itself stays in the Next data cache for 6 hours.
export const maxDuration = 60;

type PageProps = {
  params: Promise<{ state: string }>;
  searchParams: Promise<{ q?: SearchParamValue }>;
};

export async function generateMetadata({ params, searchParams }: PageProps): Promise<Metadata> {
  const { state: stateSlug } = await params;
  const query = await searchParams;
  const state = stateFromSlug(stateSlug);
  if (!state) return { title: "State not found | StarlynnCare" };
  if (!stateBrowseIsFiltered(query)) {
    permanentRedirect(stateBrowseHubPath(state.slug));
  }

  // Name-search views stay noindex under their own URL. The hub is canonical.
  const canonical = canonicalFor(stateBrowseHubPath(state.slug));
  const reg = REGULATOR_ABBR[state.code] ?? "state";
  const title =
    state.code === "AZ"
      ? `All Directed Care homes in ${state.name} | StarlynnCare`
      : state.code === "WA"
        ? `All dementia-serving homes in ${state.name} | StarlynnCare`
        : `All licensed care homes in ${state.name} | StarlynnCare`;
  const desc = clipMetaDescription(
    state.code === "AZ"
      ? `Browse Directed Care licensed homes in ${state.name}. Arizona authorizes these homes to provide memory care services (A.A.C. R9-10-816). Independent ${reg} data.`
      : state.code === "WA"
        ? `Browse Washington assisted living and adult family homes that serve people with dementia. Independent ${reg} data.`
        : `Browse licensed care homes in ${state.name} — searchable and filtered by size, citation history, and care type. Independent ${reg} data.`,
  );

  return {
    title,
    description: desc,
    alternates: { canonical },
    robots: { index: false, follow: true },
    openGraph: {
      title,
      description: desc,
      url: canonical,
      type: "website",
      images: [{ url: "/og-default.png", width: 1200, height: 630, alt: "StarlynnCare" }],
    },
    twitter: {
      card: "summary_large_image",
      title,
      description: desc,
      images: ["/og-default.png"],
    },
  };
}

export default async function StateFacilitiesPage({ params, searchParams }: PageProps) {
  const { state: stateSlug } = await params;
  const query = await searchParams;
  const state = stateFromSlug(stateSlug);
  if (!state) notFound();
  if (!stateBrowseIsFiltered(query)) {
    permanentRedirect(stateBrowseHubPath(state.slug));
  }

  const browse = await loadStateFacilitiesBrowse(state.code);
  if (browse.skipStore) await connection();
  const facilities = browse.facilities;
  const fetchError = browse.fetchError;

  const hiddenSmallCount = facilities.filter((f) => f.capacity_tier === "small").length;
  const nonSmallCount = facilities.length - hiddenSmallCount;

  const pageCanonical = canonicalFor(stateBrowseHubPath(state.slug));
  // ItemList capped at 50 entries — sufficient for Google's schema parser;
  // a full 2000-entry blob for CA would be excessively large.
  const itemListFacilities = facilities.slice(0, 50).map((f) => ({
    name: f.name,
    url: canonicalFor(`/${state.slug}/${f.city_slug}/${f.slug}`),
    facilityId: f.id,
    street: f.street,
    city: f.city,
    postalCode: f.zip,
    addressRegion: state.name,
  }));
  const setting = careSettingCopy(state.code);
  const collectionName = setting.collectionName(state.name);
  const jsonLd = [
    buildBreadcrumbList([
      { name: "Home", url: canonicalFor("/") },
      { name: collectionName, url: pageCanonical },
    ]),
    buildStateHubCollectionPage({
      name: collectionName,
      url: pageCanonical,
      state,
    }),
    buildWebPageWithReviewer({
      name: `All ${setting.hubNoun} in ${state.name} | StarlynnCare`,
      url: pageCanonical,
      description: `Browse ${setting.hubNoun} in ${state.name}, searchable by name, city, and citation history.`,
    }),
    ...(itemListFacilities.length > 0
      ? [buildItemListSchema(collectionName, pageCanonical, itemListFacilities)]
      : []),
  ];

  return (
    <>
      <JsonLd objects={jsonLd} />
      <GovernanceBar scope={state.code} />
      <SiteNav
        countStateCode={state.code}
        badge={state.name}
        ctaHref={`/${state.slug}`}
        ctaLabel={`${state.name} overview`}
        stateNavHref={`/${state.slug}`}
      />
      <main style={{ background: "var(--color-paper)" }}>
        {/* ── Header ── */}
        <div className="border-b border-paper-rule" style={{ background: "var(--color-paper-2)" }}>
          <div className="mx-auto max-w-[1280px] px-4 sm:px-6 md:px-10 py-14">
            <p className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.18em] text-rust mb-3">
              {state.name} · All facilities
            </p>
            <h1
              className="font-[family-name:var(--font-display)] font-normal tracking-[-0.02em] text-ink mb-4"
              style={{ fontSize: "clamp(36px, 4.5vw, 58px)", lineHeight: 1.05 }}
            >
              {state.name} — <em className="text-rust not-italic">every licensed facility,</em>
              <br />documented in the public record.
            </h1>
            <p className="font-[family-name:var(--font-display)] italic text-[18px] leading-[1.5] text-ink-3 max-w-[52ch] mt-3">
              Search, filter, and compare every publishable {careSettingCopy(state.code).facilityNoun} in {state.name}.
              Each listing uses state licensing inspection records.
            </p>
            <div className="mt-5 flex flex-wrap items-baseline gap-6 border-l-2 border-teal pl-5 font-[family-name:var(--font-mono)] text-[12px] text-ink-3 tracking-[0.04em]">
              <span>
                <strong className="font-semibold text-ink text-[18px]">{nonSmallCount}</strong>{" "}
                {nonSmallCount === 1 ? "facility" : "facilities"} indexed
              </span>
              {hiddenSmallCount > 0 && (
                <span className="text-ink-4">+ {hiddenSmallCount} small care homes</span>
              )}
            </div>
          </div>
        </div>

        {/* ── Facility list ── */}
        <div className="mx-auto max-w-[1280px] px-4 sm:px-6 md:px-10 pb-20">
          {fetchError && (
            <div className="mt-10 border border-gold/30 bg-gold-soft px-5 py-4 text-sm">
              <p className="font-semibold text-gold">Configuration</p>
              <p className="mt-2 text-ink-2">{fetchError}</p>
            </div>
          )}
          <FacilityListClient
            facilities={facilities}
            stateSlug={state.slug}
            regionName={state.name}
            hiddenSmallCount={hiddenSmallCount}
            citationCountsUnavailable={browse.citationCountsUnavailable}
          />
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
