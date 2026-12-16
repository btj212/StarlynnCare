import type { Metadata } from "next";
import Link from "next/link";
import { SiteNav } from "@/components/site/SiteNav";
import { SiteFooter } from "@/components/site/SiteFooter";
import { GovernanceBar } from "@/components/site/GovernanceBar";
import { JsonLd } from "@/components/seo/JsonLd";
import { canonicalFor, SITE_ORIGIN } from "@/lib/seo/canonical";
import { StatBlock, type StatItem } from "@/components/editorial/StatBlock";
import { DataFootnote } from "@/components/editorial/DataFootnote";
import { AuthorByline } from "@/components/editorial/AuthorByline";
import { GuideFacilityModule } from "@/components/articles/GuideFacilityModule";
import { EditorialHero } from "@/components/editorial/EditorialHero";
import {
  CALIFORNIA_2025,
  CALIFORNIA_METROS_2025,
  CARESCOUT_2025_RETRIEVED,
  CARESCOUT_2025_TOOL_URL,
  NATIONAL_2025,
  formatUsd,
} from "@/lib/costs/carescout2025";
import {
  buildArticleSchema,
  buildBreadcrumbList,
  buildFaqSchemaFromPairs,
} from "@/lib/seo/schema";

const PAGE_PATH = "/california/cost-guide";
const canonicalUrl = canonicalFor(PAGE_PATH);
const TITLE = "What Assisted Living and Memory Care Cost in California (2025 Median)";
const DESC =
  "California's 2025 median for assisted living (residential care) is $7,000 a month, $84,000 a year (CareScout). How bills are built, what Medicare and Medi-Cal pay, and what to ask before you sign. Reviewed by a California RN.";
const DATE_PUBLISHED = "2026-05-02";
const DATE_UPDATED = "2026-12-15";

function metro(area: string): number | null {
  return CALIFORNIA_METROS_2025.find((m) => m.area === area)?.assistedLivingMonthly ?? null;
}

const FAQ_PAIRS: Array<{ q: string; a: string }> = [
  {
    q: "What's the average cost of memory care in California?",
    a: "There is no published California median for memory care. The closest published figure is CareScout's 2025 median for an assisted living community (residential care in California): $7,000 a month, or $84,000 a year, for a private one-bedroom. Dementia care is usually billed as a higher level of care on top of the base rate, so ask each home for its full rate sheet.",
  },
  {
    q: "How much does assisted living cost per month in California cities?",
    a: "CareScout's 2025 metro medians for assisted living range from $4,605 a month in Napa to $10,495 in San Jose-Sunnyvale-Santa Clara. San Francisco-Oakland-Fremont is $8,450 and Los Angeles-Long Beach-Anaheim is $6,600. The cost by city page lists all 24 metro areas.",
  },
  {
    q: "Does Medicare pay for memory care?",
    a: "Medicare does not pay for long-term room and board in an RCFE memory care setting. It may cover short-term skilled nursing after a qualifying hospital stay, and outpatient medical services, but not the residential facility fee.",
  },
  {
    q: "Does Medi-Cal pay for memory care in California?",
    a: "Traditional Medi-Cal does not pay RCFE room and board. The Assisted Living Waiver may cover services (not rent) in participating facilities and counties, subject to eligibility and waitlists. SNF dementia units follow different Medi-Cal rules.",
  },
  {
    q: "Are memory care costs tax-deductible?",
    a: "Some medical components may qualify as itemized medical expenses if they exceed IRS thresholds. This is not tax advice; consult a CPA. Room and board alone is usually not deductible unless attributable to qualifying medical care.",
  },
  {
    q: "What is a level-of-care fee?",
    a: "A monthly add-on based on assessed care needs (points for ADLs, behaviors, medication complexity). It is the main driver of bill growth after move-in.",
  },
  {
    q: "Can long-term care insurance pay for memory care?",
    a: "Often yes, if the policy was purchased before impairment and benefit triggers are met (commonly cognitive impairment or two ADLs). Elimination periods and daily caps vary.",
  },
];

export const metadata: Metadata = {
  title: `${TITLE} | StarlynnCare`,
  description: DESC,
  alternates: { canonical: canonicalUrl },
  openGraph: {
    title: `${TITLE} | StarlynnCare`,
    description: DESC,
    url: canonicalUrl,
    type: "article",
    images: [{ url: "/og-default.png", width: 1200, height: 630, alt: "StarlynnCare" }],
  },
  twitter: {
    card: "summary_large_image",
    title: `${TITLE} | StarlynnCare`,
    description: DESC,
  },
};

const REGIONAL_STATS: StatItem[] = [
  {
    n: formatUsd(CALIFORNIA_2025.assistedLivingMonthly),
    unit: "/ mo",
    label: "California statewide median, assisted living (residential care), private one-bedroom",
    src: "CareScout 2025",
  },
  {
    n: formatUsd(metro("San Francisco-Oakland-Fremont")),
    unit: "/ mo",
    label: "San Francisco-Oakland-Fremont metro median",
    src: "CareScout 2025",
  },
  {
    n: formatUsd(metro("Los Angeles-Long Beach-Anaheim")),
    unit: "/ mo",
    label: "Los Angeles-Long Beach-Anaheim metro median",
    src: "CareScout 2025",
  },
  {
    n: formatUsd(NATIONAL_2025.assistedLivingMonthly),
    unit: "/ mo",
    label: "United States median, for comparison",
    src: "CareScout 2025",
  },
];

function Prose({ children }: { children: React.ReactNode }) {
  return (
    <div className="text-[16.5px] leading-[1.75] text-ink-2 max-w-[72ch] space-y-5">
      {children}
    </div>
  );
}

function Callout({ children }: { children: React.ReactNode }) {
  return (
    <div className="my-8 border-l-[3px] border-rust pl-5 py-1 text-[15px] leading-[1.65] text-ink-2 max-w-[66ch]">
      {children}
    </div>
  );
}

function H2({ id, children }: { id: string; children: React.ReactNode }) {
  return (
    <h2
      id={id}
      className="font-[family-name:var(--font-display)] font-normal text-[clamp(22px,3vw,32px)] leading-[1.1] tracking-[-0.01em] text-ink mt-16 mb-5"
    >
      {children}
    </h2>
  );
}

export default function CaliforniaCostGuidePage() {
  const articleLd = buildArticleSchema({
    headline: TITLE,
    description: DESC,
    url: canonicalUrl,
    datePublished: DATE_PUBLISHED,
    dateModified: DATE_UPDATED,
  });
  const jsonLd = [
    articleLd,
    buildBreadcrumbList([
      { name: "Home", url: canonicalFor("/") },
      { name: "California", url: canonicalFor("/california") },
      { name: "What memory care costs", url: canonicalUrl },
    ]),
    buildFaqSchemaFromPairs(FAQ_PAIRS, canonicalUrl),
  ];

  return (
    <>
      <JsonLd objects={jsonLd} />
      <GovernanceBar />
      <SiteNav stateSlug="california" />

      <main className="min-h-[60vh]" style={{ background: "var(--color-paper)" }}>
        <div className="border-b border-paper-rule" style={{ background: "var(--color-paper-2)" }}>
          <div className="mx-auto max-w-[860px] px-4 sm:px-6 md:px-10 py-14">
            <nav
              className="flex flex-wrap items-center gap-1.5 mb-6 font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.1em] text-ink-4"
              aria-label="Breadcrumb"
            >
              <Link href="/" className="hover:text-teal transition-colors">
                Home
              </Link>
              <span aria-hidden>›</span>
              <Link href="/california" className="hover:text-teal transition-colors">
                California
              </Link>
              <span aria-hidden>›</span>
              <span className="text-ink-3">Cost guide</span>
            </nav>

            <div className="mb-3 font-[family-name:var(--font-sans)] text-[13px] font-semibold uppercase tracking-[0.14em] text-teal inline-block">
              § Without the sales-tour quote walls
            </div>
            <h1 className="font-[family-name:var(--font-display)] font-normal text-[clamp(32px,5vw,56px)] leading-[1.04] tracking-[-0.02em] text-ink mt-3 mb-5">
              What memory care actually costs in California in <em>2026.</em>
            </h1>
            <p className="text-[18px] leading-[1.6] text-ink-3 max-w-[58ch]">
              A registered nurse walks through the real numbers: base rate, level-of-care add-ons,
              hidden fees, what Medi-Cal covers, and how to read a tour quote.
            </p>
            <div className="mt-8">
              <AuthorByline lastReviewed={DATE_UPDATED} className="border-b-0 pb-0 mb-0" />
              <GuideFacilityModule stateSlug="california" />
            </div>
            <EditorialHero
              src="/illustrations/family-financial-planning-table.png"
              alt="Illustrated family and elderly grandfather sitting at a table with a calculator and financial documents, representing the cost planning conversations families have when researching memory care"
              priority
            />
          </div>
        </div>

        <div className="mx-auto max-w-[860px] px-4 sm:px-6 md:px-10 py-14">
          <H2 id="tldr">The numbers</H2>
          <Prose>
            <ul className="list-disc pl-6 space-y-2">
              <li>
                <strong>California median, assisted living (residential care):</strong>{" "}
                {formatUsd(CALIFORNIA_2025.assistedLivingMonthly)} a month, or{" "}
                {formatUsd(CALIFORNIA_2025.assistedLivingAnnual)} a year, for a private one-bedroom.
                The national median is {formatUsd(NATIONAL_2025.assistedLivingMonthly)}.
              </li>
              <li>
                <strong>By metro:</strong> from $4,605 a month in Napa to $10,495 in San
                Jose-Sunnyvale-Santa Clara.
              </li>
              <li>
                <strong>Nursing homes:</strong> {formatUsd(CALIFORNIA_2025.nursingHomeSemiPrivateMonthly)}{" "}
                a month for a semi-private room and {formatUsd(CALIFORNIA_2025.nursingHomePrivateMonthly)}{" "}
                for a private room.
              </li>
              <li>
                <strong>Memory care:</strong> no published median exists. Homes usually bill dementia
                care as a level-of-care charge on top of the base rate; get the full rate sheet in
                writing.
              </li>
            </ul>
          </Prose>
          <DataFootnote
            source={`CareScout Cost of Care Survey 2025 (provider rates July to November 2025), ${CARESCOUT_2025_TOOL_URL}`}
            refreshed={CARESCOUT_2025_RETRIEVED}
          />

          <H2 id="bill-structure">How the bill is structured</H2>
          <Prose>
            <p>The base rate isn&apos;t the only line item. Most California families see five buckets:</p>
            <ol className="list-decimal pl-6 space-y-2 mt-3">
              <li>
                <strong>Base monthly rate:</strong> room, board, and basic supervision (the number on the
                website).
              </li>
              <li>
                <strong>Level-of-care (LOC) fees:</strong> points for bathing, medications, mobility,
                and behaviors. This is the part of the bill that grows as dementia progresses.
              </li>
              <li>
                <strong>Community or move-in fee:</strong> charged once; ask the amount and whether any
                of it is refundable.
              </li>
              <li>
                <strong>Optional services:</strong> salon, transportation, escorts, special diets.
              </li>
              <li>
                <strong>Move-out:</strong> notice-period rent, cleaning, and deposit handling.
              </li>
            </ol>
          </Prose>

          <H2 id="regional-costs">Regional variation</H2>
          <Prose>
            <p>
              CareScout&apos;s 2025 medians differ by more than $5,000 a month between California
              metro areas. A median is the middle rate reported, not a quote.
            </p>
          </Prose>
          <div className="mt-6">
            <StatBlock
              compact
              stats={REGIONAL_STATS}
              footnotes={[
                "CareScout Cost of Care Survey 2025: assisted living community, private one-bedroom (residential care in California). The survey has no memory care category.",
                "StarlynnCare does not collect or verify home prices. Confirm rates in writing before admission.",
              ]}
            />
          </div>
          <p className="mt-6 text-[15px] leading-relaxed text-ink-2 max-w-[68ch]">
            For all 24 metro medians, see{" "}
            <Link href="/california/cost-by-city" className="font-medium text-teal underline-offset-4 hover:underline">
              assisted living and memory care cost by California city
            </Link>
            . For East Bay families, the{" "}
            <Link href="/california/alameda-county" className="font-medium text-teal underline-offset-4 hover:underline">
              Alameda County hub
            </Link>{" "}
            shows the CDSS inspection record for every licensed home in the county.
          </p>

          <H2 id="whats-included">What you&apos;re paying for</H2>
          <Prose>
            <p>Most RCFE memory care bundles include:</p>
          </Prose>
          <ul className="mt-4 space-y-2 text-[15.5px] leading-[1.65] text-ink-2 list-disc pl-6 max-w-[68ch]">
            <li>Licensed setting with secured perimeter and dementia-trained staffing (verify on tour)</li>
            <li>24/7 supervision; staffing ratios vary by shift, so ask about nights and weekends</li>
            <li>ADL support, medication administration assistance, meals, programming</li>
          </ul>
          <Prose>
            <p className="mt-4">
              What memory care typically does <em>not</em> include without separate arrangement:
              24/7 skilled nursing, IV medications, complex wound care, and active rehab; those are SNF
              domains.
            </p>
          </Prose>

          <H2 id="add-ons">Common add-on charges</H2>
          <div className="mt-6 overflow-x-auto">
            <table className="w-full text-[14.5px] text-ink-2 border-collapse">
              <thead>
                <tr className="border-b-2 border-ink">
                  <th className="text-left py-3 pr-6 font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.1em] text-ink-3">
                    Service
                  </th>
                  <th className="text-left py-3 font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.1em] text-ink-3">
                    What to ask
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-paper-rule">
                {[
                  ["Higher-acuity personal care (two-person assist)", "Which care level it moves the resident to, and that level's monthly charge"],
                  ["Incontinence supplies", "Whether supplies are included or billed monthly"],
                  ["PT/OT outside Medicare", "Who provides it and the per-session rate"],
                  ["Behavioral 1:1 or dedicated attendant", "Hourly or monthly rate, and who decides when it starts"],
                  ["Companion or sitter", `Agency or in-house rate; CareScout's 2025 California median for a non-medical caregiver is $${CALIFORNIA_2025.nonMedicalCaregiverHourly} an hour`],
                ].map(([service, cost]) => (
                  <tr key={service}>
                    <td className="py-3 pr-6 text-ink-2">{service}</td>
                    <td className="py-3 text-[14px] text-ink-2">{cost}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <H2 id="medi-cal-medicare">Medi-Cal, Medicare, ALW</H2>
          <Callout>
            Traditional Medi-Cal does not pay RCFE room and board. Medicare does not pay long-term
            residential memory care. Most families pay privately, use LTC insurance, VA Aid &amp;
            Attendance, or a combination.
          </Callout>
          <Prose>
            <p>
              The{" "}
              <Link
                href="/library/medi-cal-and-memory-care"
                className="text-teal underline underline-offset-2"
              >
                Assisted Living Waiver
              </Link>{" "}
              can fund <em>services</em> in participating RCFEs for eligible beneficiaries in select
              counties. Openings are limited, and room and board stays private-pay.
            </p>
          </Prose>

          <H2 id="ltc-insurance">Long-term care insurance</H2>
          <Prose>
            <p>
              Policies vary enormously on elimination periods (often 90 days), daily vs. monthly caps,
              inflation riders, and cognitive-impairment triggers. Read the benefit triggers and
              elimination period before you file, and keep the clinician&apos;s documentation.
            </p>
          </Prose>

          <H2 id="tax">Tax considerations (not tax advice)</H2>
          <Prose>
            <p>
              Some families deduct qualifying medical expenses above IRS AGI thresholds when memory
              care is medically necessary. The definitions are strict; consult a licensed CPA and IRS
              Publication 502.
            </p>
          </Prose>

          <H2 id="hidden-traps">Hidden cost traps on tours</H2>
          <ul className="mt-4 space-y-2 text-[15.5px] leading-[1.65] text-ink-2 list-disc pl-6 max-w-[68ch]">
            <li>Annual rate increases and LOC reassessment frequency</li>
            <li>Hospitalization rent policies (full rent while hospitalized)</li>
            <li>Forced transfer triggers if needs exceed RCFE scope</li>
            <li>Community fee charged again on internal AL → memory moves</li>
          </ul>

          <H2 id="methodology">Methodology</H2>
          <Prose>
            <p>
              Cost figures on this page are CareScout&apos;s 2025 Cost of Care Survey medians, copied as
              published (the survey has no memory care category). We do not accept
              payment to alter cost figures. Operators may submit published rate sheets via{" "}
              <a href="mailto:hello@starlynncare.com" className="text-teal underline">
                hello@starlynncare.com
              </a>{" "}
              for attribution when verified.
            </p>
          </Prose>

          <div className="mt-12 pt-8 border-t border-paper-rule flex flex-col gap-3 text-[14px] text-ink-3">
            <Link href="/california" className="text-teal underline underline-offset-4">
              Browse California homes and inspection records →
            </Link>
            <Link
              href="/library/type-a-vs-type-b-deficiencies-explained"
              className="text-teal underline underline-offset-4"
            >
              Type-A vs. Type-B deficiencies →
            </Link>
            <Link href="/methodology" className="text-teal underline underline-offset-4">
              How the comparison is calculated →
            </Link>
          </div>
          <DataFootnote
            source={`${SITE_ORIGIN} · CareScout Cost of Care Survey 2025 · CDSS · IRS Pub 502 (general reference only)`}
            refreshed={DATE_UPDATED}
          />
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
