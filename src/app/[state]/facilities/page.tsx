import type { Metadata } from "next";
import { cache } from "react";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { GovernanceBar } from "@/components/site/GovernanceBar";
import { SiteNav } from "@/components/site/SiteNav";
import { SiteFooter } from "@/components/site/SiteFooter";
import { JsonLd } from "@/components/seo/JsonLd";
import { canonicalFor } from "@/lib/seo/canonical";
import { buildBreadcrumbList, buildItemListSchema, buildStateHubCollectionPage, buildWebPageWithReviewer } from "@/lib/seo/schema";
import { stateFromSlug } from "@/lib/states";
import { tryPublicSupabaseClient } from "@/lib/supabase/server";
import { FacilityListClient, type ListFacility } from "@/components/facility/FacilityListClient";
import { clipMetaDescription, REGULATOR_ABBR } from "@/lib/seo/meta";
import type { CareCategory } from "@/lib/types";
import { contentAliasFields } from "@/lib/facility/aliases";
import { todayIsoDate } from "@/lib/data/inspectionDates";
import { collectInPages } from "@/lib/data/pageSelect";
import { isCountableCitation } from "@/lib/facility/countableCitation";
import { isHiddenOrAttachedRow } from "@/lib/facility/orHold";
import { careSettingCopy } from "@/lib/city-hub/careSetting";
import { cooldownOpenNow } from "@/lib/cache/failureCooldown";
import { settleLastGoodNow } from "@/lib/cache/lastGood";
import { LruMap } from "@/lib/cache/lruMap";
import {
  browseCitationCountsUnavailable,
  stateFacilitiesRobots,
} from "@/lib/facility/recordAvailability";

export const revalidate = 21600;
export const maxDuration = 60;

type PageProps = {
  params: Promise<{ state: string }>;
};

const stateFacilitiesMemory = new LruMap<string, ListFacility[]>(32);

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const { state: stateSlug } = await params;
  const state = stateFromSlug(stateSlug);
  if (!state) return { title: "State not found | StarlynnCare" };

  const canonical = canonicalFor(`/${state.slug}/facilities`);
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

  const browse = await loadStateFacilitiesBrowse(state.code);
  const robots = stateFacilitiesRobots(browse.skipStore);

  return {
    title,
    description: desc,
    alternates: { canonical },
    ...(robots ? { robots } : {}),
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

type StateBrowseLoad = {
  facilities: ListFacility[];
  fetchError: string | null;
  citationCountsUnavailable: boolean;
  /** Failed read with nothing cached. The page calls connection() and is noindex. */
  skipStore: boolean;
};

const loadStateFacilitiesBrowse = cache(async function loadStateFacilitiesBrowse(
  stateCode: string,
): Promise<StateBrowseLoad> {
  const supabase = tryPublicSupabaseClient();
  let facilities: ListFacility[] = [];
  let fetchError: string | null = null;
  let countsIncomplete = false;
  let servedStale = false;
  let degradedSettle = false;

  if (!supabase) {
    fetchError = "Supabase is not configured.";
  } else if (cooldownOpenNow()) {
    const cached = stateFacilitiesMemory.get(stateCode);
    if (cached) facilities = cached;
    else fetchError = "The facility list could not be loaded.";
  } else {
    const facilityPage = await collectInPages<{
      id: string;
      name: string;
      city: string | null;
      street: string | null;
      zip: string | null;
      city_slug: string;
      slug: string;
      beds: number | null;
      care_category: string;
      photo_url: string | null;
      serves_memory_care: boolean;
      memory_care_disclosure_filed: boolean;
      tx_alzheimer_certified: boolean | null;
      capacity_tier: "small" | "medium" | "large" | "unknown";
      content: unknown;
      az_license_level: string | null;
      license_type: string | null;
    }>((from, to) =>
      supabase
        .from("facilities")
        .select(
          "id, name, city, street, zip, city_slug, slug, beds, care_category, photo_url, serves_memory_care, memory_care_disclosure_filed, tx_alzheimer_certified, capacity_tier, content, az_license_level, license_type",
        )
        .eq("state_code", stateCode)
        .eq("publishable", true)
        .order("name", { ascending: true })
        .order("id", { ascending: true })
        .range(from, to),
    );
    const rawFacilities = facilityPage.rows;
    const error = facilityPage.error ? { message: facilityPage.error } : null;

    if (error) {
      fetchError = error.message;
    } else {
      const raw = (rawFacilities ?? []) as Array<{
        id: string;
        name: string;
        city: string | null;
        street: string | null;
        zip: string | null;
        city_slug: string;
        slug: string;
        beds: number | null;
        care_category: string;
        photo_url: string | null;
        serves_memory_care: boolean;
        memory_care_disclosure_filed: boolean;
        tx_alzheimer_certified: boolean | null;
        capacity_tier: "small" | "medium" | "large" | "unknown";
        content: unknown;
        az_license_level: string | null;
        license_type: string | null;
      }>;

      if (raw.length > 0) {
        const ids = raw.map((f) => f.id);

        // Inspections — chunked to avoid URL-length limits and PostgREST's default
        // 1000-row cap. CA has thousands of inspections across ~2000 facilities;
        // without paging, a dense state is cut off and most homes show a blank citation count.
        const INSP_CHUNK = 150;
        const allInspData: Array<{ id: string; facility_id: string }> = [];
        for (let ci = 0; ci < ids.length; ci += INSP_CHUNK) {
          const chunk = ids.slice(ci, ci + INSP_CHUNK);
          const inspPage = await collectInPages<{ id: string; facility_id: string }>((from, to) =>
            supabase
              .from("inspections")
              .select("id, facility_id")
              .in("facility_id", chunk)
              .lte("inspection_date", todayIsoDate())
              .order("id", { ascending: true })
              .range(from, to),
          );
          if (inspPage.error) {
            console.error("[facilities] inspections chunk failed:", inspPage.error);
            countsIncomplete = true;
            break;
          }
          allInspData.push(...inspPage.rows);
        }

        const inspCountByFac = new Map<string, number>();
        const inspFacMap = new Map<string, string>();
        for (const i of allInspData) {
          inspCountByFac.set(i.facility_id, (inspCountByFac.get(i.facility_id) ?? 0) + 1);
          inspFacMap.set(i.id, i.facility_id);
        }

        const inspIds = allInspData.map((i) => i.id);

        // Deficiencies — chunked to avoid URL-length limits
        const DEF_CHUNK = 150;
        const allDefs: Array<{
          inspection_id: string;
          class: string | null;
          severity: number | null;
          code: string | null;
        }> = [];
        for (let ci = 0; ci < inspIds.length; ci += DEF_CHUNK) {
          const chunk = inspIds.slice(ci, ci + DEF_CHUNK);
          const defPage = await collectInPages<{
            inspection_id: string;
            class: string | null;
            severity: number | null;
            code: string | null;
          }>((from, to) =>
            supabase
              .from("deficiencies")
              .select("inspection_id, class, severity, code")
              .in("inspection_id", chunk)
              .order("id", { ascending: true })
              .range(from, to),
          );
          if (defPage.error) {
            console.error("[facilities] deficiencies chunk failed:", defPage.error);
            countsIncomplete = true;
            break;
          }
          allDefs.push(...defPage.rows);
        }

        const totalCitByFac = new Map<string, number>();
        const seriousCitByFac = new Map<string, number>();
        for (const d of allDefs) {
          const fid = inspFacMap.get(d.inspection_id);
          if (!fid) continue;
          if (isHiddenOrAttachedRow(stateCode, d.code)) continue;
          if (isCountableCitation(d.code)) {
            totalCitByFac.set(fid, (totalCitByFac.get(fid) ?? 0) + 1);
          }
          const isSerious = d.class === "Type A" || (d.severity ?? 0) >= 3;
          if (isSerious) seriousCitByFac.set(fid, (seriousCitByFac.get(fid) ?? 0) + 1);
        }

        facilities = raw.map((f) => ({
          id: f.id,
          name: f.name,
          city: f.city,
          street: f.street,
          zip: f.zip,
          city_slug: f.city_slug,
          slug: f.slug,
          beds: f.beds,
          care_category: f.care_category as CareCategory,
          photo_url: f.photo_url,
          serves_memory_care: f.serves_memory_care,
          memory_care_disclosure_filed: f.memory_care_disclosure_filed,
          tx_alzheimer_certified: f.tx_alzheimer_certified ?? undefined,
          capacity_tier: f.capacity_tier,
          inspections: inspCountByFac.get(f.id) ?? 0,
          serious_citations: seriousCitByFac.get(f.id) ?? 0,
          total_citations: totalCitByFac.get(f.id) ?? 0,
          az_license_level: f.az_license_level,
          license_type: f.license_type,
          ...contentAliasFields(f.content),
        }));
      }
    }
    const good = fetchError == null && !countsIncomplete;
    const settled = settleLastGoodNow({
      key: stateCode,
      value: facilities,
      good,
      store: stateFacilitiesMemory,
    });
    if (settled.servedStale) {
      facilities = settled.value;
      fetchError = null;
      servedStale = true;
    } else if (settled.degraded) {
      degradedSettle = true;
    }
  }

  const skipStore = degradedSettle || (fetchError != null && cooldownOpenNow());
  return {
    facilities,
    fetchError,
    citationCountsUnavailable: browseCitationCountsUnavailable(countsIncomplete, servedStale),
    skipStore,
  };
});

export default async function StateFacilitiesPage({ params }: PageProps) {
  const { state: stateSlug } = await params;
  const state = stateFromSlug(stateSlug);
  if (!state) notFound();

  const browse = await loadStateFacilitiesBrowse(state.code);
  if (browse.skipStore) await connection();
  const facilities = browse.facilities;
  const fetchError = browse.fetchError;

  const hiddenSmallCount = facilities.filter((f) => f.capacity_tier === "small").length;
  const nonSmallCount = facilities.length - hiddenSmallCount;

  const pageCanonical = canonicalFor(`/${state.slug}/facilities`);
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
      { name: collectionName, url: canonicalFor(`/${state.slug}`) },
      { name: "All facilities", url: pageCanonical },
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
              Each listing uses state inspection records.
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
