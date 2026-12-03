import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { GovernanceBar } from "@/components/site/GovernanceBar";
import { SiteNav } from "@/components/site/SiteNav";
import { SiteFooter } from "@/components/site/SiteFooter";
import { SectionHead } from "@/components/editorial/SectionHead";
import { listedInMemoryCareGroup } from "@/lib/city-hub/careSetting";
import { loadDraftCityHomes } from "@/lib/facility/draftCohorts";
import { draftPreviewEnabled } from "@/lib/facility/draftPreview";
import { nursingSectionTitle, otherLicensedSectionTitle } from "@/lib/facility/peerCohort";
import { formatFacilityName } from "@/lib/facility/displayName";
import { resolveListingRegion } from "@/lib/resolveListingRegion";
import { tryPublicSupabaseClient } from "@/lib/supabase/server";

export const dynamic = "force-dynamic";

type PageProps = {
  params: Promise<{ state: string; city: string }>;
};

export async function generateMetadata(): Promise<Metadata> {
  return {
    title: "Draft city list",
    robots: { index: false, follow: false },
  };
}

export default async function DraftCityPage({ params }: PageProps) {
  if (!draftPreviewEnabled()) notFound();
  const { state: stateSlug, city: citySlug } = await params;
  const supabase = tryPublicSupabaseClient();
  const region = await resolveListingRegion(stateSlug, citySlug, supabase);
  if (!region || region.state.code.length === 0) notFound();

  const homes = await loadDraftCityHomes({
    stateCode: region.state.code,
    citySlugs: region.citySlugs,
  });
  if (!homes) notFound();

  const nursing = homes.filter((home) => home.nursing);
  const residential = homes.filter((home) => !home.nursing);
  const memoryCare = residential.filter((home) =>
    listedInMemoryCareGroup({
      stateSlug: region.state.slug,
      servesMemoryCare: home.servesMemoryCare,
      memoryCareDisclosureFiled: home.memoryCareDisclosureFiled,
      txAlzheimerCertified: home.txAlzheimerCertified,
      azLicenseLevel: home.azLicenseLevel,
    }),
  );
  const other = residential.filter((home) => !memoryCare.includes(home));

  return (
    <>
      <GovernanceBar scope={region.state.code} />
      <SiteNav
        countStateCode={region.state.code}
        badge={region.state.name}
        ctaHref={`/${region.state.slug}/facilities`}
        ctaLabel={`Browse ${region.state.name} facilities`}
        stateNavHref={`/${region.state.slug}`}
      />
      <main className="bg-paper px-4 py-12 md:px-8">
        <div className="mx-auto max-w-[1280px]">
          <p className="font-[family-name:var(--font-mono)] text-[12px] tracking-[0.04em] text-ink-3">
            Draft preview. These homes are not in the live city list. robots noindex, nofollow.
          </p>
          <h1 className="mt-4 font-[family-name:var(--font-display)] text-[40px] leading-tight text-ink">
            {region.name}
          </h1>
          {memoryCare.length > 0 ? (
            <section className="mt-10">
              <SectionHead
                label="Memory care"
                title={<>Memory care in {region.name} <em>({memoryCare.length})</em></>}
              />
              <ul className="mt-6 space-y-2">
                {memoryCare.map((home) => (
                  <li key={home.id}>
                    <Link
                      href={`/draft/${region.state.slug}/${home.citySlug}/${home.slug}`}
                      className="text-ink underline"
                    >
                      {formatFacilityName(home.name)}
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          ) : null}
          {other.length > 0 ? (
            <section className="mt-12">
              <SectionHead
                label="Other licensed homes"
                title={<>{otherLicensedSectionTitle(region.name)} <em>({other.length})</em></>}
              />
              <ul className="mt-6 space-y-2">
                {other.map((home) => (
                  <li key={home.id}>
                    <Link
                      href={`/draft/${region.state.slug}/${home.citySlug}/${home.slug}`}
                      className="text-ink underline"
                    >
                      {formatFacilityName(home.name)}
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          ) : null}
          {nursing.length > 0 ? (
            <section className="mt-12">
              <SectionHead
                label="Nursing homes"
                title={<>{nursingSectionTitle(region.name)} <em>({nursing.length})</em></>}
              />
              <ul className="mt-6 space-y-2">
                {nursing.map((home) => (
                  <li key={home.id}>
                    <Link
                      href={`/draft/${region.state.slug}/${home.citySlug}/${home.slug}`}
                      className="text-ink underline"
                    >
                      {formatFacilityName(home.name)}
                    </Link>
                  </li>
                ))}
              </ul>
            </section>
          ) : null}
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
