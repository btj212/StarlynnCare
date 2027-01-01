import { OnlineStateNotes } from "@/components/facility/profile/OnlineStateNotes";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound, permanentRedirect, redirect } from "next/navigation";
import { connection } from "next/server";
import {
  INSPECTION_RECORDS_UNAVAILABLE,
  facilityMetadataRobots,
  profileSkipsStoredPage,
} from "@/lib/facility/recordAvailability";
import { SiteNav } from "@/components/site/SiteNav";
import { SiteFooter } from "@/components/site/SiteFooter";
import { GovernanceBar } from "@/components/site/GovernanceBar";
import { JsonLd } from "@/components/seo/JsonLd";
import { SectionHead } from "@/components/editorial/SectionHead";
import { RelatedFacilities } from "@/components/facility/RelatedFacilities";
import {
  InspectionFullText,
  VisitHeading,
  hasPrintableFindings,
} from "@/components/facility/profile/inspectionBlocks";
import { FacilityOfferProvider } from "@/components/facility/offer/FacilityOfferProvider";
import { FacilityOfferBar } from "@/components/facility/FacilityOfferBar";
import { RecordBrief } from "@/components/facility/profile/RecordBrief";
import { FacilityRecordOfferButton } from "@/components/facility/profile/FacilityHero";
import { assignOffer } from "@/lib/facility/offers";
import { loadFacilityProfile, type FacilityProfile } from "@/lib/facility/loadFacilityProfile";
import { facilityDisplayName } from "@/lib/facility/aliases";
import { formatFacilityName } from "@/lib/facility/displayName";
import { displayCityName } from "@/lib/resolveListingRegion";
import { canonicalFor } from "@/lib/seo/canonical";
import { profileRobotsNoindex } from "@/lib/quality/gate";
import { buildFacilityInspectionsDescription, buildFacilityReportsTitle, clipMetaDescription } from "@/lib/seo/meta";
import { buildBreadcrumbList, buildWebPageWithReviewer } from "@/lib/seo/schema";
import { canonicalCitySlug } from "@/lib/redirects/saintCityAliases";
import { stateFromSlug } from "@/lib/states";
import { FullHistoryWaitlist } from "@/components/facility/profile/FullHistoryWaitlist";
import { OlderVisits } from "@/components/facility/profile/OlderVisits";
import { listedOlderVisits } from "@/lib/facility/olderVisits";
import { buildRecordBrief } from "@/lib/facility/recordBrief";
import { recordIntro, recordText } from "@/lib/facility/recordText";
import { isPdfPointer } from "@/lib/facility/citationTextKind";
import { todayIsoDate } from "@/lib/data/inspectionDates";
import {
  OR_INSPECTIONS_PAGE_SUMMARY,
  OR_PEER_COMPARISON_HIDDEN,
  isOregon,
  orHomeWithholdsCitationClaims,
} from "@/lib/facility/orHold";
import { OrRegulatoryActionsList, OrViolationsList } from "@/components/facility/profile/OrViolationsList";

export const revalidate = 604800;
export const maxDuration = 60;
// Same ISR opt-in as the profile, including a page with no stored snapshot.
// The inspections page is its own segment, so it needs its own empty
// generateStaticParams. connection() runs only when the read failed.
export const dynamicParams = true;
export function generateStaticParams(): Array<{ state: string; city: string; facility: string }> {
  return [];
}

type PageProps = {
  params: Promise<{ state: string; city: string; facility: string }>;
};

function isProfile(result: Awaited<ReturnType<typeof loadFacilityProfile>>): result is FacilityProfile {
  return typeof result === "object" && result !== null && "facility" in result;
}

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const { state: stateSlug, city: citySlug, facility: facilitySlug } = await params;
  const state = stateFromSlug(stateSlug);
  const result = await loadFacilityProfile({ stateSlug, regionSlug: citySlug, facilitySlug, detail: "full" });
  if (!state || !isProfile(result)) {
    return { title: "Inspection reports | StarlynnCare", robots: { index: false, follow: true } };
  }
  if (profileSkipsStoredPage(result)) await connection();

  const { facility } = result;
  const city = displayCityName(facility.city, facility.city_slug) || state.name;
  const name = facilityDisplayName(facility);
  const record = recordText(result, facility.state_code);
  const withheld = orHomeWithholdsCitationClaims({ state: facility.state_code });
  const title = buildFacilityReportsTitle({ name, stateName: state.name, city, full: record.full && !withheld });
  const canonical = canonicalFor(
    `/${state.slug}/${canonicalCitySlug(state.code, facility.city_slug)}/${facility.slug}/inspections`,
  );
  const description = result.degraded
    ? clipMetaDescription(`${name} in ${city}, ${state.name}. ${INSPECTION_RECORDS_UNAVAILABLE}`)
    : clipMetaDescription(
        buildFacilityInspectionsDescription({
          name,
          city,
          stateName: state.name,
          stateCode: facility.state_code,
          record,
        }),
      );

  const tourQs = (facility.content as { tour_questions?: string[] } | null)?.tour_questions;
  const robots = facilityMetadataRobots({
    draft: false,
    degraded: result.degraded,
    thin:
      profileRobotsNoindex({
        legacy: {
          stateCode: facility.state_code,
          beds: facility.beds,
          deficiencyCount: result.totals.allTimeDeficiencies,
          inspectionCount: result.totals.inspections,
          reviewCount: result.reviews.length,
          tourQuestionCount: tourQs?.length ?? 0,
          photoCount: result.photoUrls.length,
        },
        home: {
          ...facility,
          title,
          h1: name,
          canonical,
          inspections: result.gateInspections,
          jsonLd: result.jsonLd,
        },
      }) || !hasPrintableFindings(result),
  });

  return {
    title,
    description,
    alternates: { canonical },
    ...(robots ? { robots } : {}),
    openGraph: { title, description, url: canonical, type: "website" },
  };
}

export default async function FacilityInspectionsPage({ params }: PageProps) {
  const { state: stateSlug, city: regionSlug, facility: facilitySlug } = await params;
  const result = await loadFacilityProfile({ stateSlug, regionSlug, facilitySlug, detail: "full" });

  if (typeof result === "object" && result !== null && "kind" in result && result.kind === "redirect") {
    const canonicalCity = result.canonicalCitySlug ?? regionSlug;
    permanentRedirect(`/${stateSlug}/${canonicalCity}/${result.canonicalSlug}/inspections`);
  }
  if (result === "not_found") redirect(`/${stateSlug}/${regionSlug}`);
  if (!isProfile(result)) notFound();
  if (profileSkipsStoredPage(result)) await connection();

  const profile = result;
  const { facility, state, cfg, inspections, deficienciesByInspection } = profile;
  const record = recordText(profile, facility.state_code);
  const visitList = listedOlderVisits(inspections);
  const name = facilityDisplayName(facility);
  const legalName = formatFacilityName(facility.name);
  const city = displayCityName(facility.city, facility.city_slug) || state.name;
  const profileHref = `/${state.slug}/${facility.city_slug}/${facility.slug}`;
  const pageUrl = canonicalFor(`${profileHref}/inspections`);
  const offer = assignOffer(facility.id, facility.state_code);

  const jsonLd = [
    buildBreadcrumbList([
      { name: "Home", url: canonicalFor("/") },
      { name: state.name, url: canonicalFor(`/${state.slug}`) },
      { name: city, url: canonicalFor(`/${state.slug}/${facility.city_slug}`) },
      { name, url: canonicalFor(profileHref) },
      { name: "Inspection reports", url: pageUrl },
    ]),
    buildWebPageWithReviewer({
      name: `${name}: inspection reports and citations`,
      url: pageUrl,
    }),
  ];

  return (
    <>
      <JsonLd objects={jsonLd} />
      <GovernanceBar scope={facility.state_code} />
      <SiteNav
        countStateCode={facility.state_code}
        badge={state.name}
        ctaHref={`/${state.slug}`}
        ctaLabel={`Browse ${state.name} facilities`}
        stateNavHref={`/${state.slug}`}
      />
      {/* Same records offer as the profile. Reports pages get most search
          clicks, and before this only visitors who reached the profile saw it. */}
      <FacilityOfferProvider
        offer={offer}
        facilityId={facility.id}
        facilityName={facility.name}
        stateCode={facility.state_code}
      >
      <main className="bg-paper">
        <div className="border-b border-paper-rule" style={{ background: "var(--color-paper-2)" }}>
          <div className="mx-auto max-w-[1280px] px-4 py-12 sm:px-6 md:px-[60px]">
            <nav
              aria-label="Breadcrumb"
              className="mb-4 font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.14em] text-ink-3"
            >
              <Link href={`/${state.slug}`} className="hover:text-ink">{state.name}</Link>
              {" / "}
              <Link href={`/${state.slug}/${facility.city_slug}`} className="hover:text-ink">{city}</Link>
              {" / "}
              <Link href={profileHref} className="hover:text-ink">{name}</Link>
            </nav>
            <h1
              className="mb-4 font-[family-name:var(--font-display)] font-normal tracking-[-0.02em] text-ink"
              style={{ fontSize: "clamp(32px, 4.2vw, 52px)", lineHeight: 1.07 }}
            >
              {name}: <em className="text-rust not-italic">inspection reports</em>
            </h1>
            {legalName !== name ? (
              <p className="mb-3 font-[family-name:var(--font-sans)] text-[15px] text-ink-3">
                Licensed as {legalName}
              </p>
            ) : null}
            <p className="max-w-[62ch] text-[17px] leading-relaxed text-ink-3">
              {profile.degraded ? (
                INSPECTION_RECORDS_UNAVAILABLE
              ) : orHomeWithholdsCitationClaims({ state: facility.state_code }) ? (
                <>
                  {OR_INSPECTIONS_PAGE_SUMMARY}{" "}
                  <Link href={profileHref} className="font-semibold text-teal underline underline-offset-4">
                    Open the {name} profile
                  </Link>{" "}
                  for the home&rsquo;s summary and costs.
                </>
              ) : (
                <>
                  {recordIntro(record, { name, city, stateCode: state.code })}{" "}
              <Link href={profileHref} className="font-semibold text-teal underline underline-offset-4">
                Open the {name} profile
              </Link>{" "}
              for the home&rsquo;s summary, costs and nearby homes.
                </>
              )}
            </p>
            {profile.degraded ? null : (
              <div className="mt-6">
                <FacilityRecordOfferButton inspectionRows={profile.totals.inspectionRows} />
              </div>
            )}
          </div>
        </div>

        <div className="mx-auto max-w-[1280px] px-4 py-14 sm:px-6 md:px-[60px]">
          {profile.degraded ? null : (
            <RecordBrief
              brief={buildRecordBrief({
                inspections,
                deficienciesByInspection,
                cfg,
                stateCode: facility.state_code,
                stateName: state.name,
                hiddenNewestYear: profile.hiddenNewestYear,
                today: todayIsoDate(),
              })}
              facilityId={facility.id}
              facilityName={name}
              stateCode={facility.state_code}
            />
          )}
          {profile.degraded ? (
            <p className="text-[15px] text-ink-3">{INSPECTION_RECORDS_UNAVAILABLE}</p>
          ) : inspections.length === 0 ? (
            <p className="text-[15px] text-ink-3">
              No inspection visits in the last three years are on file for this home.
            </p>
          ) : (
            <>
              <SectionHead
                label="Inspection history"
                title={
                  <>
                    {inspections.length} {inspections.length === 1 ? "visit" : "visits"}, <em>most recent first.</em>
                  </>
                }
              />
              <div className="space-y-6">
                {visitList.shown.map((insp) => {
                  const defs = deficienciesByInspection.get(insp.id) ?? [];
                  return (
                    <section
                      key={insp.id}
                      id={`inspection-${insp.id}`}
                      className="scroll-mt-28 rounded-[18px] border border-clearing-rule-2 bg-clearing-card px-5 py-5 shadow-[var(--shadow-card)] md:px-7"
                    >
                      <VisitHeading
                        insp={insp}
                        findingCount={defs.filter((def) => !isPdfPointer(def)).length}
                        pdfOnly={defs.some(isPdfPointer)}
                        stateCode={profile.facility.state_code}
                        cfg={cfg}
                      />
                      <InspectionFullText
                        insp={insp}
                        defs={defs}
                        cfg={cfg}
                        hideRuleCodes={orHomeWithholdsCitationClaims({ state: facility.state_code })}
                      />
                    </section>
                  );
                })}
                <OlderVisits count={visitList.count} visitIds={visitList.older.map((insp) => insp.id)}>
                  {visitList.older.map((insp) => {
                    const defs = deficienciesByInspection.get(insp.id) ?? [];
                    return (
                      <section
                        key={insp.id}
                        id={`inspection-${insp.id}`}
                        className="scroll-mt-28 rounded-[18px] border border-clearing-rule-2 bg-clearing-card px-5 py-5 shadow-[var(--shadow-card)] md:px-7"
                      >
                        <VisitHeading
                          insp={insp}
                          findingCount={defs.filter((def) => !isPdfPointer(def)).length}
                          pdfOnly={defs.some(isPdfPointer)}
                          stateCode={profile.facility.state_code}
                          cfg={cfg}
                        />
                        <InspectionFullText
                        insp={insp}
                        defs={defs}
                        cfg={cfg}
                        hideRuleCodes={orHomeWithholdsCitationClaims({ state: facility.state_code })}
                      />
                      </section>
                    );
                  })}
                </OlderVisits>
              </div>
            </>
          )}
          {profile.hiddenOlderCount > 0 &&
          profile.hiddenOldestYear !== null &&
          profile.hiddenNewestYear !== null ? (
            <FullHistoryWaitlist
              facilityId={facility.id}
              facilityName={facility.name}
              stateCode={facility.state_code}
              hiddenCount={profile.hiddenOlderCount}
              oldestYear={profile.hiddenOldestYear}
              newestYear={profile.hiddenNewestYear}
            />
          ) : null}
          <OrViolationsList rows={profile.orViolations ?? []} unavailable={profile.orReportsUnavailable} />
          <OrRegulatoryActionsList
            rows={profile.orRegulatoryActions ?? []}
            unavailable={profile.orReportsUnavailable}
          />
          <OnlineStateNotes stateCode={facility.state_code} checkedAt={facility.state_records_checked_at} />
          <aside className="mt-10 rounded-[18px] border border-clearing-rule-2 bg-clearing-card px-5 py-5 shadow-[var(--shadow-card)] md:px-7">
            <p className="m-0 text-[16px] leading-relaxed text-ink-2">
              {OR_PEER_COMPARISON_HIDDEN && isOregon(facility.state_code) ? (
                <>
                  This page is the record. The profile for {name} puts it in context: a summary of each
                  visit, listed costs, and questions to ask on a tour.{" "}
                </>
              ) : (
                <>
                  This page is the record. The profile for {name} puts it in context: a summary of each
                  visit, how the home compares with its peers, listed costs, and questions to ask on a tour.{" "}
                </>
              )}
              <Link href={profileHref} className="font-semibold text-teal underline underline-offset-4">
                Open the {name} profile
              </Link>
              .
            </p>
          </aside>
          {cfg.regulatorPortalUrl && (
            <p className="mt-8 font-[family-name:var(--font-mono)] text-[11.5px] uppercase tracking-[0.06em] text-ink-3">
              Source: {cfg.agencyLong}.{" "}
              <a
                href={cfg.regulatorPortalUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="border-b border-rust pb-px text-rust"
              >
                {cfg.agencyShort} inspection portal →
              </a>
            </p>
          )}
          <RelatedFacilities
            facilityId={facility.id}
            citySlug={facility.city_slug}
            stateSlug={state.slug}
          />
        </div>
        {profile.degraded ? null : (
          <FacilityOfferBar inspectionRows={profile.totals.inspectionRows} />
        )}
      </main>
      </FacilityOfferProvider>
      <SiteFooter />
    </>
  );
}
