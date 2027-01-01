import type { Metadata } from "next";
import Link from "next/link";
import { notFound, redirect, permanentRedirect } from "next/navigation";
import { connection } from "next/server";
import {
  facilityMetadataRobots,
  INSPECTION_RECORDS_UNAVAILABLE,
  profileSkipsStoredPage,
} from "@/lib/facility/recordAvailability";
import { SiteNav } from "@/components/site/SiteNav";
import { SiteFooter } from "@/components/site/SiteFooter";
import { GovernanceBar } from "@/components/site/GovernanceBar";
import { JsonLd } from "@/components/seo/JsonLd";
import { canonicalFor } from "@/lib/seo/canonical";
import { inspectionRecordsHeld } from "@/lib/facility/pageCopy";
import { buildFacilityDescription, buildFacilityTitle, clipMetaDescription } from "@/lib/seo/meta";
import { formatRecordDate } from "@/lib/format/formatRecordDate";
import { facilityDisplayName } from "@/lib/facility/aliases";
import { displayCityName } from "@/lib/resolveListingRegion";
import { canonicalCitySlug } from "@/lib/redirects/saintCityAliases";
import { stateFromSlug } from "@/lib/states";

import { loadFacilityProfile } from "@/lib/facility/loadFacilityProfile";
import { hasAnyInspection } from "@/lib/facility/inspectionPresence";
import { snapshotSeverityForCopyFromSnapshot } from "@/lib/facility/pageCopy";
import { draftPreviewEnabled } from "@/lib/facility/draftPreview";
import { COHORT_MIGRATION_NOTE } from "@/lib/facility/peerCohort";
import { dementiaAcceptanceTier } from "@/lib/facility/memoryCareBasis";
import { isNursingHome } from "@/lib/facility/productionAllowList";
import { listLicenseLabel } from "@/lib/city-hub/licenseLabel";
import { loadFacilityCosts } from "@/lib/cost/loadFacilityCosts";
import { ComplianceFlagBanner } from "@/components/facility/ComplianceFlag";
import { dshsFormsUrl } from "@/lib/facility/complianceFlag";

// Section components
import { FacilitySubNav } from "@/components/facility/profile/FacilitySubNav";
import { FacilityHero } from "@/components/facility/profile/FacilityHero";
import { FacilityQuickFacts } from "@/components/facility/profile/FacilityQuickFacts";
import { FacilitySnapshot } from "@/components/facility/profile/FacilitySnapshot";
import { FacilityPeerRank } from "@/components/facility/profile/FacilityPeerRank";
import { FacilityCost } from "@/components/facility/profile/FacilityCost";
import { FacilityRecord } from "@/components/facility/profile/FacilityRecord";
import { FacilityRules, type SerializableRuleCard } from "@/components/facility/profile/FacilityRules";
import { FacilityTourPrep } from "@/components/facility/profile/FacilityTourPrep";
import { FacilityFaq } from "@/components/facility/profile/FacilityFaq";
import { FacilityOfferBar } from "@/components/facility/FacilityOfferBar";
import { FacilityOfferProvider } from "@/components/facility/offer/FacilityOfferProvider";
import { FacilityFullInspections } from "@/components/facility/profile/FacilityFullInspections";
import { FacilitySiblings } from "@/components/facility/profile/FacilitySiblings";
import { NearbyFacilities } from "@/components/facility/profile/NearbyFacilities";
import { assignOffer } from "@/lib/facility/offers";
import { profileRobotsNoindex } from "@/lib/quality/gate";
import { isArticleApproved } from "@/lib/content/articleReview";
import { HOW_TO_CHECK } from "@/lib/content/howToCheckArticles";
import { isHiddenState } from "@/lib/states";

import { AuthorByline } from "@/components/editorial/AuthorByline";
import { ShortlistButton } from "@/components/shortlist/ShortlistButton";

/** State-specific guide pages that exist today — omit links for states without a live article. */
async function facilityEditorialLinks(
  stateCode: string,
  stateName: string,
  memoryCare: boolean,
): Promise<Array<{ href: string; label: string }>> {
  const licensingHref: Partial<Record<string, string>> = {
    TX: "/texas/type-a-b-c-licensing",
    OR: "/oregon/memory-care-licensing",
    WA: "/washington/memory-care-licensing",
    MN: "/minnesota/memory-care-licensing",
    PA: "/pennsylvania/memory-care-licensing",
    AZ: "/arizona/memory-care-licensing",
  };
  const vsNursingHref: Partial<Record<string, string>> = {
    TX: "/texas/memory-care-vs-nursing-home",
    OR: "/oregon/memory-care-vs-nursing-home",
    WA: "/washington/memory-care-vs-nursing-home",
    MN: "/minnesota/memory-care-vs-nursing-home",
    PA: "/pennsylvania/memory-care-vs-nursing-home",
    AZ: "/arizona/memory-care-vs-nursing-home",
  };

  const links: Array<{ href: string; label: string }> = [];
  if (isHiddenState(stateCode)) return links;

  if (stateCode === "CA") {
    links.push({
      href: "/library/type-a-vs-type-b-deficiencies-explained",
      label: "Understanding citations: Type A vs. Type B deficiencies →",
    });
  } else {
    const lic = licensingHref[stateCode];
    if (lic) links.push({ href: lic, label: `Memory care licensing in ${stateName} →` });
  }

  links.push({ href: "/library/when-is-it-time-for-memory-care", label: "When is it time for memory care? →" });
  links.push({ href: "/library/memory-care-vs-nursing-home", label: "Memory care vs. nursing home →" });

  if (stateCode === "CA") {
    links.push({ href: "/california/cost-guide", label: "What memory care costs in California →" });
  } else if (stateCode === "PA") {
    links.push({ href: "/pennsylvania/what-is-a-personal-care-home", label: "What is a personal care home in Pennsylvania? →" });
    links.push({ href: "/pennsylvania/personal-care-home-vs-assisted-living", label: "Personal care home vs. assisted living →" });
    links.push({ href: "/pennsylvania/personal-care-home-cost", label: "What does a PA personal care home cost? →" });
  } else {
    const vs = vsNursingHref[stateCode];
    if (vs) links.push({ href: vs, label: `Memory care vs. nursing home in ${stateName} →` });
  }

  links.push({ href: "/methodology", label: "How a profile uses inspection records →" });

  const howTo = HOW_TO_CHECK[stateCode as keyof typeof HOW_TO_CHECK];
  if (howTo && (await isArticleApproved(howTo.path))) {
    links.push({
      href: howTo.path,
      label: `How to check a ${stateName} memory care inspection record →`,
    });
  }

  if (!memoryCare) return links.filter((link) => !/memory care/i.test(link.label));
  return links;
}

// Kept components
import { ReviewsSection } from "@/components/reviews/ReviewsSection";
import { RelatedFacilities } from "@/components/facility/RelatedFacilities";
import { FacilityHomeReported } from "@/components/facility/profile/FacilityHomeReported";
import { MetroNearbyFacilities } from "@/components/facility/MetroNearbyFacilities";
import { SameOperatorFacilities } from "@/components/facility/SameOperatorFacilities";
import { FacilityBrowseLinks } from "@/components/facility/FacilityBrowseLinks";
import { ReportListingForm } from "@/components/facility/ReportListingForm";
import { loadPreviousLicensesAtAddress } from "@/lib/facility/previousLicense";
import { PreviousLicenseNote } from "@/components/facility/profile/PreviousLicenseNote";
import { PreviousFacilityInspections } from "@/components/facility/profile/PreviousFacilityInspections";

export const revalidate = 604800;
export const maxDuration = 60;
// Empty generateStaticParams marks this segment ISR. Nothing is built ahead
// of time. An unknown facility is rendered on demand and stored for seven
// days, including a page whose comparison snapshot is not stored yet.
// A failed facility or inspection read calls connection(), which throws
// DynamicServerError on this route. That render is not stored. A cold
// failure returns HTTP 500, not the 200 noindex notice a fully dynamic
// render would show.
export const dynamicParams = true;
export function generateStaticParams(): Array<{ state: string; city: string; facility: string }> {
  return [];
}

type PageProps = {
  params: Promise<{ state: string; city: string; facility: string }>;
};

export async function generateFacilityMetadata(
  { params }: PageProps,
  opts: { draft?: boolean } = {},
): Promise<Metadata> {
  const draft = opts.draft === true && draftPreviewEnabled();
  const { state: stateSlug, city: citySlug, facility: facilitySlug } = await params;
  const state = stateFromSlug(stateSlug);
  if (!state) return { title: "Facility | StarlynnCare" };

  const result = await loadFacilityProfile({
    stateSlug,
    regionSlug: citySlug,
    facilitySlug,
    detail: "summary",
    draft,
  });
  if (result === "not_found" || result === "unconfigured") {
    return { title: "Facility | StarlynnCare" };
  }
  // Redirect (clean-slug alias or city-slug rewrite) — metadata generated after resolution.
  if (typeof result === "object" && "kind" in result && result.kind === "redirect") {
    return { title: "Facility | StarlynnCare" };
  }

  const profile = result as import("@/lib/facility/loadFacilityProfile").FacilityProfile;
  // A failed facility or inspection read must not be stored. connection()
  // throws DynamicServerError on this ISR route. A missing snapshot is
  // stored: the record renders without the comparison block.
  if (profileSkipsStoredPage(profile)) await connection();
  const { facility } = profile;
  const canonical = canonicalFor(
    `/${state.slug}/${canonicalCitySlug(state.code, facility.city_slug)}/${facility.slug}`,
  );

  // Data-driven meta title + description. Same last visit as the profile header.
  const lastInspectionDate = profile.latestInspection?.date ?? null;
  const lastInspectedLabel = profile.latestInspection
    ? formatRecordDate(profile.latestInspection.date, profile.latestInspection.precision)
    : null;
  const displayName = facilityDisplayName(facility);
  const cityLabel = displayCityName(facility.city, facility.city_slug) || state.name;

  let title = buildFacilityTitle({
    name: displayName,
    stateName: state.name,
    stateCode: facility.state_code,
    waFacilityType: facility.wa_facility_type,
    dementiaTier: dementiaAcceptanceTier(facility),
    city: cityLabel,
    citationCount: profile.totals.deficiencies,
    citationsByInspection: profile.totals.citationsByInspection,
    citationsByYear: profile.totals.citationsByYear,
    inspectionCount: profile.totals.inspections,
    reviewCount: profile.reviews.length,
    lastInspectionDate,
    azLicenseLevel: facility.az_license_level,
    licenseLabel: listLicenseLabel({
      stateCode: facility.state_code,
      care_category: facility.care_category,
      license_type: facility.license_type,
      mo_level_of_care: facility.mo_level_of_care,
      mn_dementia_care_licensed: facility.mn_dementia_care_licensed,
      az_license_level: facility.az_license_level,
      facility_type: facility.facility_type,
    }),
  });

  const checkedOn = facility.state_records_checked_at?.slice(0, 10) ?? null;
  const noInspectionData = !hasAnyInspection(profile.totals.inspectionRows);
  const noReportsPosted =
    !noInspectionData &&
    facility.state_code === "WA" &&
    checkedOn != null &&
    profile.totals.inspections === 0 &&
    profile.totals.deficiencies === 0 &&
    !profile.latestVisit &&
    !profile.complianceFlag;
  const metaSeverity = snapshotSeverityForCopyFromSnapshot(profile.snapshot, {
    beds: facility.beds,
    noInspectionData,
    draft: Boolean(profile.draftCohorts),
  });
  let desc = clipMetaDescription(
    noReportsPosted
      ? `${displayName} has no DSHS reports posted as of ${checkedOn}.`
      : buildFacilityDescription({
          name: displayName,
          stateName: state.name,
          stateCode: facility.state_code,
          city: cityLabel,
          citationCount: profile.totals.deficiencies,
          inspectionCount: profile.totals.inspections,
          reviewCount: profile.reviews.length,
          agency: profile.cfg.agencyShort,
          lastInspected: lastInspectedLabel,
          heldCount: profile.totals.allTimeDeficiencies,
          olderCitation: profile.totals.olderCitation,
          lastCitationDate: profile.totals.lastCitationAllTime,
          earliestInspectionDate: profile.totals.earliestInspectionDate,
          inspectionRows: profile.totals.inspectionRows,
          basisRecorded: profile.memoryCareBasis.recorded,
          nursingHome: isNursingHome({
            id: facility.id,
            stateCode: facility.state_code,
            name: facility.name,
            licenseType: facility.license_type,
            facilityType: facility.facility_type,
            orFacilityType: facility.or_facility_type,
            waFacilityType: facility.wa_facility_type,
            moLevelOfCare: facility.mo_level_of_care,
          }),
          severityValue: metaSeverity.value,
          severityPeerMedian: metaSeverity.peerMedian,
          peerSentence: noInspectionData ? null : profile.draftCohorts?.peerSentence ?? null,
          windowMonths: profile.cfg.inspectionWindowMonths,
          bedsKnown: facility.beds != null,
          licenseType: facility.license_type,
          recordsHeld: inspectionRecordsHeld({
            windowInspectionCount: profile.totals.inspections,
            windowComplaintCount: facility.state_code === "WA" ? profile.windowComplaints : 0,
            hiddenOlderCount: profile.hiddenOlderCount,
            lightDates: profile.gateInspections.map((row) => row.date),
          }),
        }),
  );
  if (profile.degraded) {
    title = buildFacilityTitle({
      name: displayName,
      stateName: state.name,
      stateCode: facility.state_code,
      waFacilityType: facility.wa_facility_type,
      dementiaTier: dementiaAcceptanceTier(facility),
      city: cityLabel,
      citationCount: null,
      inspectionCount: null,
      reviewCount: profile.reviews.length,
      lastInspectionDate: null,
      azLicenseLevel: facility.az_license_level,
      licenseLabel: listLicenseLabel({
        stateCode: facility.state_code,
        care_category: facility.care_category,
        license_type: facility.license_type,
        mo_level_of_care: facility.mo_level_of_care,
        mn_dementia_care_licensed: facility.mn_dementia_care_licensed,
        az_license_level: facility.az_license_level,
        facility_type: facility.facility_type,
      }),
    });
    desc = clipMetaDescription(
      `${displayName} in ${cityLabel}, ${state.name}. ${INSPECTION_RECORDS_UNAVAILABLE}`,
    );
  }

  // Publishable profiles stay indexable. City hubs still omit thin Arizona
  // small homes from the listed count; the sitemap includes every publishable page.
  const tourQs = (facility.content as { tour_questions?: string[] } | null)
    ?.tour_questions;
  const isThin = profileRobotsNoindex({
    legacy: {
      stateCode: facility.state_code,
      beds: facility.beds,
      deficiencyCount: profile.totals.allTimeDeficiencies,
      inspectionCount: profile.totals.inspections,
      reviewCount: profile.reviews.length,
      tourQuestionCount: tourQs?.length ?? 0,
      photoCount: profile.photoUrls.length,
    },
    home: {
      ...facility,
      title,
      h1: displayName,
      canonical,
      inspections: profile.gateInspections,
      jsonLd: profile.jsonLd,
    },
  });

  const robots = facilityMetadataRobots({ draft, degraded: profile.degraded, thin: isThin });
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
      images: [{ url: facility.photo_url ?? "/og-default.png", alt: displayName }],
    },
    twitter: {
      card: "summary_large_image",
      title,
      description: desc,
      images: [facility.photo_url ?? "/og-default.png"],
    },
  };
}

export async function generateMetadata(props: PageProps): Promise<Metadata> {
  return generateFacilityMetadata(props);
}

export async function FacilityProfilePage(
  { params }: PageProps,
  opts: { draft?: boolean } = {},
) {
  const draft = opts.draft === true && draftPreviewEnabled();
  if (opts.draft === true && !draftPreviewEnabled()) notFound();
  const { state: stateSlug, city: regionSlug, facility: facilitySlug } = await params;

  const result = await loadFacilityProfile({
    stateSlug,
    regionSlug,
    facilitySlug,
    detail: "summary",
    draft,
  });

  // Supabase not configured — show a dev hint
  // Permanent redirect: covers two cases:
  //   1. Clean-slug alias → canonical suffixed slug (same city, e.g. ecumen-north-branch → ecumen-north-branch-mn652)
  //   2. City-slug rewrite after Census Geocoder (e.g. /utah/salt-lake-city/monument-… → /utah/taylorsville/monument-…)
  if (typeof result === "object" && result !== null && "kind" in result && result.kind === "redirect") {
    const canonicalCity = result.canonicalCitySlug ?? regionSlug;
    permanentRedirect(`/${stateSlug}/${canonicalCity}/${result.canonicalSlug}`);
  }

  if (result === "unconfigured") {
    return (
      <>
        <SiteNav badge="" />
        <main className="border-b border-sc-border bg-paper px-6 py-20 md:px-8">
          <div className="mx-auto max-w-[680px] rounded-lg border border-gold/30 bg-gold-soft px-5 py-4 text-sm text-ink-2">
            <p className="font-semibold text-gold">Configuration</p>
            <p className="mt-2">
              Supabase is not configured. Set NEXT_PUBLIC_SUPABASE_URL and
              NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY in .env.local.
            </p>
          </div>
        </main>
        <SiteFooter />
      </>
    );
  }

  // Unpublished or missing facility — redirect to city hub rather than hard 404.
  // Preserves crawl budget for the ~550 previously-crawled-but-unpublishable URLs.
  if (result === "not_found") redirect(`/${stateSlug}/${regionSlug}`);

  const profile = result as import("@/lib/facility/loadFacilityProfile").FacilityProfile;
  // Same opt-out as generateFacilityMetadata. connection() throws
  // DynamicServerError, so a failed read is HTTP 500 and is not stored.
  // A later failure does not replace a page that was already stored.
  if (profileSkipsStoredPage(profile)) await connection();
  const { facility, state, county, backHref, backLabel } = profile;
  const costRows = await loadFacilityCosts([facility.id]);
  const offer = assignOffer(facility.id, facility.state_code);
  const previousLicenses = await loadPreviousLicensesAtAddress({
    id: facility.id,
    stateCode: facility.state_code,
    street: facility.street,
    zip: facility.zip,
    stateSlug: state.slug,
  });

  return (
    <>
      <JsonLd objects={profile.jsonLd} />
      {/* DOM reorder: <main> (H1) is first in source; GovernanceBar+SiteNav use flex order:-1 to appear visually above it. */}
      <div className="flex flex-col">
        <FacilityOfferProvider
          offer={offer}
          facilityId={facility.id}
          facilityName={facility.name}
          stateCode={facility.state_code}
        >
        <main className="bg-paper">
        <ComplianceFlagBanner flag={profile.complianceFlag} placement="top" stateCode={facility.state_code} />
        {/* Sticky sub-nav */}
        <FacilitySubNav profile={profile} />

        {/* § 00 · Hero */}
        <FacilityHero profile={profile} />
        {draft ? (
          <p className="mx-auto max-w-[1280px] px-4 py-3 font-[family-name:var(--font-mono)] text-[12px] tracking-[0.04em] text-ink-3 md:px-8">
            {COHORT_MIGRATION_NOTE}
          </p>
        ) : null}
        <PreviousLicenseNote licenses={previousLicenses} />

        {/*
          Mobile-first ordering. High-intent mobile visitors must reach the hard
          facts (peer rank + citation record) before the photo/map context.
          Below md we reorder via CSS `order`; at md+ everything resets to the
          editorial source order (QuickFacts → Snapshot → Peer → CTAs → Record).
          DOM order is unchanged, so SEO/E-E-A-T crawl order is preserved.
        */}
        <div className="flex flex-col">
          {/* Quick facts strip */}
          <div className="order-1 md:order-none">
            <FacilityQuickFacts profile={profile} />
          </div>

          {/* § 01 · Snapshot — gallery + map (deferred below the facts on mobile) */}
          <div className="order-6 md:order-none">
            <FacilitySnapshot profile={profile} />
          </div>

          {/* § 02 · Peer comparison — dark band */}
          {!hasAnyInspection(profile.totals.inspectionRows) ? null : (
          <div className="order-2 md:order-none">
            <FacilityPeerRank profile={profile} />
          </div>
          )}

          {/* Shortlist save */}
          <div className="order-5 md:order-none border-b border-paper-rule" style={{ background: "var(--color-paper-2)" }}>
            <div className="mx-auto max-w-[1280px] px-4 md:px-8 py-4 flex items-center gap-4">
              <span className="text-sm text-ink-3">Save for comparison:</span>
              <ShortlistButton
                pill
                item={{
                  id: facility.id,
                  name: facility.name,
                  slug: facility.slug,
                  city_slug: facility.city_slug,
                  state_slug: state.slug,
                  city: facility.city ?? null,
                  beds: facility.beds ?? null,
                  total_citations: profile.totals.deficiencies,
                  serious_citations: profile.totals.typeA,
                  inspections: profile.totals.inspections,
                  care_category: facility.care_category,
                }}
              />
            </div>
          </div>

          {/* § 03 · Citation record — timeline + heatmap + inspection list */}
          <div className="order-3 md:order-none">
            <ComplianceFlagBanner flag={profile.complianceFlag} placement="section" stateCode={facility.state_code} />
            <FacilityRecord profile={profile} />
          </div>
        </div>

        {/* What the home itself told us, when it has answered. Renders nothing otherwise. */}
        <FacilityHomeReported facilityId={facility.id} />

        <FacilityCost
          rows={costRows}
          stateCode={facility.state_code}
          stateName={state.name}
          memoryCare={
            !isNursingHome({
              id: facility.id,
              stateCode: facility.state_code,
              name: facility.name,
              licenseType: facility.license_type,
              facilityType: facility.facility_type,
              orFacilityType: facility.or_facility_type,
              waFacilityType: facility.wa_facility_type,
              moLevelOfCare: facility.mo_level_of_care,
            }) &&
            (facility.serves_memory_care === true || profile.memoryCareBasis.kind === "memory-care")
          }
        />

        {/* § 04 · Rulebook accordion (hidden when state has no rules configured) */}
        <FacilityRules
          recordsUnavailable={profile.degraded}
          citationsWithheld={profile.orCitationClaimsWithheld === true}
          rulesCards={profile.rulesCards.map(({ id, icon, question, regCite, plain, ask, citedDate }) => ({
            id,
            icon,
            question,
            regCite,
            plain,
            ask,
            citedDate: profile.degraded || profile.orCitationClaimsWithheld ? null : citedDate,
          } satisfies SerializableRuleCard))}
        />

        {/* § 05 · Tour prep cards (hidden when < 3 tour questions) */}
        <FacilityTourPrep profile={profile} />

        <FacilityFaq pairs={profile.faqPairs} />

        {/* § 07 · Full inspection record */}
        <FacilityFullInspections profile={profile} />

        {/* Methodology credibility cap — RN reviewer, placed after the verbatim
            findings (the "View raw inspection records" target). Kept in DOM for
            E-E-A-T; sits below the data as an editorial sign-off, not a top byline. */}
        <div className="border-y border-paper-rule bg-paper-2">
          <div className="mx-auto max-w-[1280px] px-4 md:px-8 py-8 md:py-9">
            <AuthorByline bare />
          </div>
        </div>

        {/* § 08 · Nearby sibling facilities */}
        <NearbyFacilities profile={profile} />
        <FacilitySiblings profile={profile} />

        {/* Sticky Watch bar — fixed position, shown at 40% scroll or 20s */}
        <FacilityOfferBar inspectionRows={profile.totals.inspectionRows} />

        {/* Reviews, discovery, and correction form */}
        <div className="mx-auto max-w-[1280px] space-y-14 px-4 pb-20 pt-14 md:px-8">
          <ReviewsSection
            facilityId={facility.id}
            initialReviews={profile.reviews}
            reviewsUnavailable={profile.degradedReasons.some((reason) => reason.startsWith("reviews"))}
          />

          <FacilityBrowseLinks
            cityDisplayName={
              facility.city ??
              facility.city_slug
                .replace(/-/g, " ")
                .replace(/\b\w/g, (c) => c.toUpperCase())
            }
            citySlug={facility.city_slug}
            stateSlug={state.slug}
            stateDisplayName={state.name}
            county={county}
          />

          <RelatedFacilities
            facilityId={facility.id}
            citySlug={facility.city_slug}
            stateSlug={state.slug}
            memoryCare={
              facility.serves_memory_care === true || profile.memoryCareBasis.kind === "memory-care"
            }
          />

          <MetroNearbyFacilities
            facilityId={facility.id}
            citySlug={facility.city_slug}
            stateSlug={state.slug}
            memoryCare={
              facility.serves_memory_care === true || profile.memoryCareBasis.kind === "memory-care"
            }
          />

          <SameOperatorFacilities
            facilityId={facility.id}
            operatorName={facility.operator_name}
            stateSlug={state.slug}
          />

          {/* Editorial resource links */}
          <div className="border-t border-paper-rule pt-8 flex flex-col gap-3 sm:flex-row sm:flex-wrap sm:gap-6 text-[13.5px]">
            {(await facilityEditorialLinks(
              facility.state_code,
              state.name,
              profile.memoryCareBasis.kind === "memory-care" || facility.serves_memory_care === true,
            )).map(({ href, label }) => (
              <a key={href} href={href} className="text-teal hover:underline underline-offset-4">
                {label}
              </a>
            ))}
          </div>

          <ReportListingForm
            facilityId={facility.id}
            facilityName={facility.name}
            confirmHref={`/${state.slug}/${facility.city_slug}/${facility.slug}/confirm`}
          />
        </div>
        <PreviousFacilityInspections facilities={profile.previousFacilitiesAtAddress} />
        </main>
        </FacilityOfferProvider>
        <div className="-order-1">
          <GovernanceBar scope={facility.state_code} />
          <SiteNav countStateCode={facility.state_code} badge={state.name} ctaHref={`/${state.slug}`} ctaLabel={`Browse ${state.name} facilities`} stateNavHref={`/${state.slug}`} />
        </div>
      </div>

      <SiteFooter />
    </>
  );
}

export default function FacilityPage(props: PageProps) {
  return FacilityProfilePage(props);
}
