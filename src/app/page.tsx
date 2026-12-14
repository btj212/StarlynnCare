import type { Metadata } from "next";
import { connection } from "next/server";
import { GovernanceBar } from "@/components/site/GovernanceBar";
import { SiteNav } from "@/components/site/SiteNav";
import { SiteFooter } from "@/components/site/SiteFooter";
import { JsonLd } from "@/components/seo/JsonLd";
import { canonicalFor, SITE_ORIGIN } from "@/lib/seo/canonical";
import {
  buildBreadcrumbList,
  buildFaqSchemaFromPairs,
  buildHomeOrganizationGraph,
  buildPersonSchema,
  buildWebPageWithReviewer,
} from "@/lib/seo/schema";
import { classifyCoverage, coverageStateNames } from "@/lib/coverage";
import { buildNationalFaqs } from "@/lib/content/stateFaqs";
import {
  SampleFacilityRotationProvider,
} from "@/components/home/SampleFacilityRotation";
import { COVERED_STATES } from "@/lib/states";
import { MobileDigestBar } from "@/components/mobile/MobileDigestBar";
import { MobileNationalHomeView } from "@/components/mobile/MobileNationalHomeView";
import { NationalHomeSections } from "@/components/national-home/NationalHomeSections";
import { loadNationalHomeData } from "@/lib/data/nationalHome";
import { tryPublicSupabaseClient } from "@/lib/supabase/server";
import { seededShuffle, SAMPLE_CARD_ROTATION_COUNT } from "@/lib/data/stateHub";
import {
  comparisonFieldsFromSnapshot,
  type HomeSampleFacility,
} from "@/components/home/homeSampleFacilityTypes";
import type { CareCategory } from "@/lib/types";

export const revalidate = 3600;

const homeCanonical = canonicalFor("/");

const _stateNameList = COVERED_STATES.map((s) => s.name).join(", ");
const _homeDesc = `Licensed elder-care facilities with state inspection records across ${COVERED_STATES.length} states (${_stateNameList}). Public regulator data, independent family resource.`;

export const metadata: Metadata = {
  title: "Licensed elder-care facilities, with state inspection records | StarlynnCare",
  description: _homeDesc,
  alternates: { canonical: homeCanonical },
  openGraph: {
    title: "Licensed elder-care facilities, with state inspection records | StarlynnCare",
    description: _homeDesc,
    url: homeCanonical,
    type: "website",
    images: [{ url: "/og-default.png", width: 1200, height: 630, alt: "StarlynnCare" }],
  },
  twitter: {
    card: "summary_large_image",
    images: ["/og-default.png"],
  },
};

async function loadGradeCardFacilities(): Promise<HomeSampleFacility[]> {
  const supabase = tryPublicSupabaseClient();
  if (!supabase) return [];

  // Paginate to cover all publishable facilities — PostgREST defaults to 1000
  // rows which would cut off WA/MN facilities from the rotation pool.
  const { data: idRows } = await supabase
    .from("facilities")
    .select("id")
    .eq("publishable", true)
    .in("state_code", COVERED_STATES.map((s) => s.code))
    .range(0, 4999);

  const allIds = (idRows ?? []).map((r: { id: string }) => r.id);
  const hourSeed = Math.floor(Date.now() / 3600000);
  const pickedIds = seededShuffle(allIds, hourSeed).slice(0, SAMPLE_CARD_ROTATION_COUNT);
  if (pickedIds.length === 0) return [];

  const { data: pickedRows } = await supabase
    .from("facilities")
    .select("id, name, city, state_code, slug, city_slug, license_number, beds, care_category")
    .in("id", pickedIds);

  const rowById = new Map((pickedRows ?? []).map((r) => [r.id as string, r]));
  const ordered = pickedIds.map((id) => rowById.get(id)).filter((r): r is NonNullable<typeof r> => r != null);

  return (
    await Promise.all(
      ordered.map(async (picked) => {
        const { data: snap } = await supabase.rpc("facility_snapshot", { p_facility_id: picked.id });
        return {
          ...picked,
          care_category: picked.care_category as CareCategory,
          ...comparisonFieldsFromSnapshot(snap, picked.beds as number | null, picked.state_code as string),
        } satisfies HomeSampleFacility;
      }),
    )
  ).filter(Boolean);
}

export default async function Home() {
  const [data, gradeCardFacilities] = await Promise.all([
    loadNationalHomeData(),
    loadGradeCardFacilities(),
  ]);
  if (data.fetchError) await connection();

  // Single homepage @graph chains Organization ↔ WebSite ↔ founder ↔ reviewer Person
  // so search engines can read the editorial trust chain in one node graph.
  const coverage = classifyCoverage(data.states);
  const nationalFaqs = buildNationalFaqs(coverage);
  const founderPersonNode = buildPersonSchema({
    id: `${SITE_ORIGIN}/about#person-blake-jones`,
    name: "Blake Jones",
    jobTitle: "Co-founder, StarlynnCare",
    description:
      "Co-founder leading product narrative, data partnerships, and responsible distribution of state licensing records.",
    image: "/images/about/blake-jones.png",
    url: `${SITE_ORIGIN}/about#person-blake-jones`,
  });
  const homeJsonLd = [
    buildHomeOrganizationGraph({ founderPersonNode }),
    buildBreadcrumbList([{ name: "Home", url: homeCanonical }]),
    buildWebPageWithReviewer({
      name: "Licensed elder-care facilities, with state inspection records | StarlynnCare",
      url: homeCanonical,
      description: `No sales calls. Public inspection data from ${coverage.indexedStateCount} states — ${coverageStateNames(coverage)}.`,
      datePublished: "2025-01-01T00:00:00Z",
      dateModified: data.lastRefreshed,
    }),
    buildFaqSchemaFromPairs(nationalFaqs, homeCanonical),
  ];

  return (
    <>
      <JsonLd objects={homeJsonLd} />

      <SampleFacilityRotationProvider facilities={gradeCardFacilities}>
        <div className="m-app md:hidden">
          <main>
            <MobileNationalHomeView data={data} />
          </main>
        </div>
        <MobileDigestBar />

        <div className="hidden md:block">
          <GovernanceBar scope="national" />
          <SiteNav
            countStateCode={undefined}
            badge=""
            ctaHref="/states"
            ctaLabel="licensed facilities nationwide"
            national
          />

          <main>
            <NationalHomeSections data={data} />
          </main>

          <SiteFooter />
        </div>
      </SampleFacilityRotationProvider>
    </>
  );
}
