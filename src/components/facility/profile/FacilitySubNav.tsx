import Link from "next/link";
import type { FacilityProfile } from "@/lib/facility/loadFacilityProfile";
import { FacilitySubNavAnchors } from "@/components/facility/profile/FacilitySubNavAnchors";
import { OfferTriggerButton } from "@/components/facility/offer/FacilityOfferProvider";
import { hasAnyInspection } from "@/lib/facility/inspectionPresence";

export function FacilitySubNav({ profile }: { profile: FacilityProfile }) {
  const { facility, state, region, county, rulesCards, tourQuestions, faqPairs } = profile;

  const backHref = region
    ? `/${state.slug}/${region.slug}`
    : `/${state.slug}/${facility.city_slug}`;

  const hideMissingRecord =
    profile.totals.inspectionRows != null && !hasAnyInspection(profile.totals.inspectionRows);

  type Anchor = { href: string; label: string; show: boolean };
  const anchors: Anchor[] = [
    { href: "#reviews", label: "Reviews", show: profile.reviews.length > 0 },
    { href: "#snapshot", label: "Snapshot", show: true },
    { href: "#peer", label: "Peer comparison", show: !hideMissingRecord },
    { href: "#record", label: "Record", show: !hideMissingRecord },
    { href: "#rules", label: "Rules", show: rulesCards.length > 0 },
    { href: "#tour", label: "Tour", show: tourQuestions.length >= 3 },
    { href: "#faq", label: "Questions", show: faqPairs.length > 0 },
    { href: "#full-record", label: "Inspection history", show: !hideMissingRecord },
  ].filter((a) => a.show);

  // Mobile chip order leads with the hard facts (peer rank, record) and pushes
  // the photo/map Snapshot to the end — matching the mobile section reordering.
  const mobileAnchors: Anchor[] = [
    ...anchors.filter((a) => a.href !== "#snapshot"),
    ...anchors.filter((a) => a.href === "#snapshot"),
  ];

  return (
    <div className="fp-subnav sticky top-[52px] z-30 border-b border-clearing-rule bg-clearing-bg/92 backdrop-blur-[20px]">
      <div className="mx-auto max-w-[1280px] px-4 sm:px-6 md:px-[60px]">
        <div className="flex items-center justify-between gap-4 py-3">
          {/* Breadcrumb */}
          <nav
            className="hidden items-center gap-1.5 font-[family-name:var(--font-sans)] text-[12px] tracking-[0.02em] md:flex"
            aria-label="Page location"
          >
            <Link href={`/${state.slug}`} className="border-b border-teal/40 pb-px text-ink hover:text-teal">
              {state.name}
            </Link>
            <span className="text-ink-4">/</span>
            <Link href={backHref} className="border-b border-teal/40 pb-px text-ink hover:text-teal">
              {region?.name ?? county?.name ?? facility.city ?? state.name}
            </Link>
            <span className="text-ink-4">/</span>
            <span className="text-ink-3">{facility.name}</span>
          </nav>

          <FacilitySubNavAnchors anchors={anchors} />

          {/* Mobile "jump to facts" chips — horizontally scrollable, one tap to
              the peer comparison / citation record a high-intent visitor came for.
              Right-edge fade signals scrollability instead of a hard text cut. */}
          <nav
            className="flex min-w-0 flex-1 items-center gap-1.5 overflow-x-auto md:hidden [scrollbar-width:none] [-ms-overflow-style:none] [&::-webkit-scrollbar]:hidden [mask-image:linear-gradient(to_right,#000_90%,transparent)]"
            aria-label="On this page"
          >
            {mobileAnchors.map((a) => (
              <a
                key={a.href}
                href={a.href}
                className="shrink-0 whitespace-nowrap rounded-full border border-clearing-rule-2 bg-clearing-card px-2.5 py-1 font-[family-name:var(--font-sans)] text-[11px] font-semibold uppercase tracking-[0.06em] text-ink-2 transition-colors active:bg-teal active:text-white"
              >
                {a.label}
              </a>
            ))}
          </nav>

          {/* Actions — offer CTA on all viewports (A/B test must be visible on mobile) */}
          <div className="flex shrink-0 items-center gap-2">
            {hideMissingRecord ? null : <OfferTriggerButton size="compact" />}
          </div>
        </div>
      </div>
    </div>
  );
}
