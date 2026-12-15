import Link from "next/link";
import { GovernanceBar } from "@/components/site/GovernanceBar";
import { SiteNav } from "@/components/site/SiteNav";
import { SiteFooter } from "@/components/site/SiteFooter";
import { SectionHead } from "@/components/editorial/SectionHead";
import { DataFootnote } from "@/components/editorial/DataFootnote";
import { UpdatedStamp } from "@/components/editorial/UpdatedStamp";
import { JsonLd } from "@/components/seo/JsonLd";
import { FacilityListClient, type ListFacility } from "@/components/facility/FacilityListClient";

export type MemoryCareCrumb = { name: string; href?: string };

type Props = {
  jsonLd: object[];
  stateCode: string;
  stateSlug: string;
  stateName: string;
  placeName: string;
  crumbs: MemoryCareCrumb[];
  h1: string;
  lede: string;
  regulatorAbbr: string;
  facilities: ListFacility[];
  allHomesHref: string;
  allHomesLabel: string;
  citationCountsUnavailable: boolean;
  updatedIsoDate?: string | null;
};

/**
 * Memory care list page body. Only homes with the memory care label on their
 * state record reach this view; the route checks that before it renders.
 */
export function MemoryCareListView(props: Props) {
  const {
    jsonLd,
    stateCode,
    stateSlug,
    stateName,
    placeName,
    crumbs,
    h1,
    lede,
    regulatorAbbr,
    facilities,
    allHomesHref,
    allHomesLabel,
    citationCountsUnavailable,
    updatedIsoDate,
  } = props;
  const onlySmallHomes = facilities.length > 0 && facilities.every((f) => f.capacity_tier === "small");

  return (
    <>
      <JsonLd objects={jsonLd} />
      <GovernanceBar scope={stateCode} />
      <SiteNav
        countStateCode={stateCode}
        badge={stateName}
        ctaHref={`/${stateSlug}/facilities`}
        ctaLabel={`Browse ${stateName} facilities`}
        stateNavHref={`/${stateSlug}`}
      />
      <main className="min-h-[60vh]" style={{ background: "var(--color-paper)" }}>
        <div
          className="border-b border-clearing-rule"
          style={{
            background:
              "linear-gradient(180deg, var(--color-clearing-tint) 0%, var(--color-clearing-bg) 100%)",
          }}
        >
          <div className="mx-auto max-w-[1280px] px-4 py-12 sm:px-6 md:px-[60px]">
            <nav
              className="mb-5 flex flex-wrap items-center gap-1.5 font-[family-name:var(--font-sans)] text-[12px] tracking-[0.02em] text-ink-4"
              aria-label="Breadcrumb"
            >
              {crumbs.map((crumb, i) => (
                <span key={`${crumb.name}-${i}`} className="flex items-center gap-1.5">
                  {i > 0 && <span aria-hidden>›</span>}
                  {crumb.href ? (
                    <Link href={crumb.href} className="transition-colors hover:text-teal">
                      {crumb.name}
                    </Link>
                  ) : (
                    <span className="text-ink-3">{crumb.name}</span>
                  )}
                </span>
              ))}
            </nav>

            <h1
              className="mb-4 font-[family-name:var(--font-display)] font-normal tracking-[-0.02em] text-ink"
              style={{ fontSize: "clamp(36px, 5vw, 56px)", lineHeight: 1.05 }}
            >
              {h1}
            </h1>
            <p
              id="hub-lede"
              className="max-w-[54ch] font-[family-name:var(--font-sans)] text-[18px] leading-[1.5] text-ink-3 sm:text-[19px]"
            >
              {lede}
            </p>
            {updatedIsoDate && <UpdatedStamp isoDate={updatedIsoDate} />}
            <p className="mt-6">
              <Link
                href={allHomesHref}
                className="font-[family-name:var(--font-sans)] text-[14px] font-semibold text-teal underline underline-offset-4"
              >
                {allHomesLabel}
              </Link>
            </p>
          </div>
        </div>

        <section id="memory-care-homes" className="mx-auto max-w-[1280px] px-4 pt-14 pb-10 sm:px-6 md:px-[60px]">
          <SectionHead
            label="§ 1 · The homes"
            title={
              <>
                Homes with the <em>memory care label</em> in {placeName}
              </>
            }
          />
          <FacilityListClient
            facilities={facilities}
            stateSlug={stateSlug}
            regionName={placeName}
            hiddenSmallCount={0}
            initialShowSmall={onlySmallHomes}
            smallHomesSection
            citationCountsUnavailable={citationCountsUnavailable}
          />
        </section>

        <section className="mx-auto max-w-[1280px] px-4 pb-20 sm:px-6 md:px-[60px]">
          <SectionHead
            label="§ 2 · The label"
            title={
              <>
                What the <em>memory care label</em> means here
              </>
            }
          />
          <div className="max-w-[62ch] font-[family-name:var(--font-sans)] text-[17px] leading-[1.6] text-ink-2">
            <p className="mb-4">
              The memory care label comes from each home&rsquo;s own record. It is not a rating, and it
              does not mean a home is better or safer. Each home&rsquo;s profile shows the record behind
              its label and every inspection we hold.
            </p>
            <p>
              Inspection and citation records come from {regulatorAbbr}. Homes in {placeName} without
              the label are on the full list of licensed homes.
            </p>
          </div>
          <DataFootnote
            source={`${regulatorAbbr} inspection and license records`}
            note={`${facilities.length} homes with the memory care label in ${placeName}, ${stateName}`}
          />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
