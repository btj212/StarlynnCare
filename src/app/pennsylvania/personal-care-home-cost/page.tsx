import type { Metadata } from "next";
import Link from "next/link";
import { SiteNav } from "@/components/site/SiteNav";
import { SiteFooter } from "@/components/site/SiteFooter";
import { GovernanceBar } from "@/components/site/GovernanceBar";
import { JsonLd } from "@/components/seo/JsonLd";
import { canonicalFor } from "@/lib/seo/canonical";
import { AuthorByline } from "@/components/editorial/AuthorByline";
import { GuideFacilityModule } from "@/components/articles/GuideFacilityModule";
import { DataFootnote } from "@/components/editorial/DataFootnote";
import { GuideAnswer } from "@/components/editorial/GuideAnswer";
import { EditorialHero } from "@/components/editorial/EditorialHero";
import {
  buildArticleSchema,
  buildBreadcrumbList,
  buildFaqSchemaFromPairs,
} from "@/lib/seo/schema";

const PAGE_PATH = "/pennsylvania/personal-care-home-cost";
const canonicalUrl = canonicalFor(PAGE_PATH);
const ARTICLE_HEADLINE =
  "What Does Assisted Living or a Personal Care Home Cost in Pennsylvania?";
const TITLE = "Assisted Living Cost in Pennsylvania: 2025 Median, PCH and ALR";
const DESC =
  "Pennsylvania's 2025 median for assisted living is $76,218 a year, about $6,352 a month (CareScout). What Medicaid and SSI can pay, and how to read a home's PA DHS inspection record.";
const DATE_PUBLISHED = "2026-06-09";
const DATE_UPDATED = "2026-12-15";
const CARESCOUT_PA_URL =
  "https://www.businesswire.com/news/home/20260302535651/en/CareScout-Releases-2025-Cost-of-Care-Data-for-Pennsylvania";
const DHS_PCH_STATS_URL =
  "https://www.pa.gov/agencies/dhs/resources/data-reports/personal-care-homes-monthly-report.html";
const DIRECT_ANSWER =
  "CareScout's 2025 Cost of Care Survey puts the Pennsylvania median for an assisted living community at $76,218 a year, about $6,352 a month, for a private one-bedroom. The national median is $74,400. The survey reports one statewide figure for personal care homes and assisted living residences together. Medicaid home and community-based services do not pay room and board, so most residents pay the base rate privately. A higher rate does not mean a better inspection record; read the PA DHS record for each home.";

const FAQ_PAIRS: Array<{ q: string; a: string }> = [
  {
    q: "How much does assisted living or a personal care home cost in Pennsylvania per month?",
    a: "CareScout's 2025 Cost of Care Survey reports a Pennsylvania median of $76,218 a year for an assisted living community, which is about $6,352 a month for a private one-bedroom. Half of the surveyed rates were above that figure and half below. The survey does not report personal care homes and assisted living residences separately. CareScout's online tool also shows medians for metro areas. Ask each home for its written rate sheet, because the base rate and the add-on fees vary from home to home.",
  },
  {
    q: "How does that compare with a nursing home in Pennsylvania?",
    a: "The same 2025 survey reports a Pennsylvania median of $143,445 a year for a semi-private nursing home room (about $11,954 a month) and $164,250 a year for a private room (about $13,688 a month). Nursing homes provide skilled nursing care, which personal care homes and assisted living residences are not licensed to provide in the same way.",
  },
  {
    q: "What is typically included in the monthly rate?",
    a: "Rate sheets usually separate a base rate for the room, meals, and housekeeping from charges for personal care. Medication help, incontinence supplies, dementia care, and transportation may be billed separately. Before signing, ask for the complete fee schedule, what triggers a care-level reassessment, and how much notice the home gives before a rate change.",
  },
  {
    q: "Does Pennsylvania Medicaid pay for a personal care home or assisted living residence?",
    a: "Not for room and board. Federal rules do not let Medicaid home and community-based services pay room and board. Through Community HealthChoices, Pennsylvania can provide some services to eligible residents who live in a personal care home or an assisted living residence. Residents who receive SSI may also qualify for Pennsylvania's state supplement for personal care home residents. In September 2026, PA DHS reported that 335 of the state's 992 licensed personal care homes had at least one resident on SSI, so ask each home whether it accepts SSI residents.",
  },
  {
    q: "What is the LIFE program?",
    a: "LIFE (Living Independence for the Elderly) is Pennsylvania's name for PACE, a joint Medicare and Medicaid program for people 55 and older who meet a nursing facility level of care and live in a LIFE service area. It covers health and support services. If your family member may move to a personal care home, ask the local LIFE provider how it handles that move before enrolling.",
  },
  {
    q: "Is memory care more expensive than standard assisted living in Pennsylvania?",
    a: "CareScout's 2025 Pennsylvania release does not report a separate memory care median, so there is no published statewide figure to compare. Ask each home whether its secured dementia care unit has its own rate, and get both rate sheets in writing.",
  },
  {
    q: "How do I compare cost against quality for Pennsylvania homes?",
    a: "Price tells you nothing about a home's inspection history. On StarlynnCare, each Pennsylvania profile lists the home's PA DHS inspections and the regulations cited, with links to the state's source, so you can read the record before you call for a rate quote.",
  },
];

export const metadata: Metadata = {
  title: TITLE,
  description: DESC,
  alternates: { canonical: canonicalUrl },
  openGraph: {
    title: TITLE,
    description: DESC,
    url: canonicalUrl,
    type: "article",
    images: [{ url: "/illustrations/family-financial-planning-table.png", width: 1200, height: 900, alt: "Illustrated family and elderly grandfather sitting at a table with a calculator and financial documents, representing Pennsylvania families planning personal care home costs" }],
  },
  twitter: { card: "summary_large_image", title: TITLE, description: DESC },
};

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

function Prose({ children }: { children: React.ReactNode }) {
  return (
    <div className="text-[16.5px] leading-[1.75] text-ink-2 max-w-[72ch] space-y-5">
      {children}
    </div>
  );
}

export default function PersonalCareHomeCostPage() {
  const jsonLd = [
    buildArticleSchema({
      headline: ARTICLE_HEADLINE,
      description: DESC,
      url: canonicalUrl,
      datePublished: DATE_PUBLISHED,
      dateModified: DATE_UPDATED,
    }),
    buildBreadcrumbList([
      { name: "Home", url: canonicalFor("/") },
      { name: "Pennsylvania", url: canonicalFor("/pennsylvania") },
      { name: "Pennsylvania guides", url: canonicalFor("/pennsylvania/guides") },
      { name: "Personal care home cost", url: canonicalUrl },
    ]),
    buildFaqSchemaFromPairs(FAQ_PAIRS, canonicalUrl),
  ];

  return (
    <>
      <JsonLd objects={jsonLd} />
      <GovernanceBar />
      <SiteNav stateSlug="pennsylvania" />
      <main className="min-h-[60vh]" style={{ background: "var(--color-paper)" }}>
        <div className="border-b border-paper-rule" style={{ background: "var(--color-paper-2)" }}>
          <div className="mx-auto max-w-[860px] px-4 sm:px-6 md:px-10 py-14">
            <nav
              className="flex flex-wrap items-center gap-1.5 mb-6 font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.1em] text-ink-4"
              aria-label="Breadcrumb"
            >
              <Link href="/" className="hover:text-teal transition-colors">Home</Link>
              <span aria-hidden>›</span>
              <Link href="/pennsylvania" className="hover:text-teal transition-colors">Pennsylvania</Link>
              <span aria-hidden>›</span>
              <Link href="/pennsylvania/guides" className="hover:text-teal transition-colors">Guides</Link>
              <span aria-hidden>›</span>
              <span className="text-ink-3">Personal care home cost</span>
            </nav>
            <div className="mb-3 font-[family-name:var(--font-sans)] text-[13px] font-semibold uppercase tracking-[0.14em] text-teal inline-block">
              Pennsylvania cost guide · PCH + ALR · 2025 survey
            </div>
            <h1 className="font-[family-name:var(--font-display)] font-normal text-[clamp(28px,4.5vw,48px)] leading-[1.08] tracking-[-0.02em] text-ink mt-3 mb-5">
              {ARTICLE_HEADLINE}
            </h1>
            <p className="text-[18px] leading-[1.6] text-ink-3 max-w-[62ch]">{DESC}</p>
            <GuideAnswer
              q="How much does assisted living or a personal care home cost in Pennsylvania?"
              a={DIRECT_ANSWER}
              jumps={[
                { href: "#medians", label: "2025 medians" },
                { href: "#faq", label: "FAQ" },
              ]}
              action={{
                href: "/pennsylvania/facilities",
                label: "Compare Pennsylvania homes and inspection records",
              }}
            />
            <div className="mt-8">
              <AuthorByline lastReviewed={DATE_UPDATED} className="border-b-0 pb-0 mb-0" />
              <GuideFacilityModule stateSlug="pennsylvania" />
            </div>
            <EditorialHero
              src="/illustrations/family-financial-planning-table.png"
              alt="Illustrated family and elderly grandfather sitting at a table with a calculator and financial documents, representing the cost planning conversations Pennsylvania families have when researching personal care home pricing"
              priority
            />
          </div>
        </div>

        <div className="mx-auto max-w-[860px] px-4 sm:px-6 md:px-10 py-14">
          <aside className="rounded-lg border border-paper-rule bg-paper-2 px-5 py-6 text-[16px] leading-[1.7] text-ink-2">
            <p className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.12em] text-rust mb-3">
              The short version
            </p>
            <ul className="list-disc pl-5 space-y-2.5">
              <li>
                The 2025 Pennsylvania median for an assisted living community is{" "}
                <strong className="font-medium text-ink">$76,218 a year</strong>, about $6,352 a
                month for a private one-bedroom. The national median is $74,400.
              </li>
              <li>
                That figure covers personal care homes and assisted living residences together. The
                survey does not report them separately, or report a memory care median.
              </li>
              <li>
                <strong className="font-medium text-ink">Medicaid does not pay room and board</strong>{" "}
                in a personal care home or assisted living residence. Residents on SSI may qualify for
                a state supplement, but only some homes accept SSI residents.
              </li>
              <li>
                Price is not a quality signal. Read each home&apos;s PA DHS inspection record on its
                StarlynnCare profile before you call for a rate quote.
              </li>
            </ul>
          </aside>

          <H2 id="medians">Pennsylvania median costs in 2025</H2>
          <Prose>
            <p>
              These are the Pennsylvania medians from{" "}
              <a href={CARESCOUT_PA_URL} className="text-teal underline underline-offset-2" rel="noopener">
                CareScout&apos;s 2025 Cost of Care Survey
              </a>
              , which collected provider rates from July through November 2025. A median is the
              middle rate reported, not a quote for any one home.
            </p>
          </Prose>

          <div className="mt-6 overflow-x-auto rounded-lg border border-paper-rule">
            <table className="w-full text-[15px] leading-[1.6]">
              <thead>
                <tr style={{ background: "var(--color-paper-2)" }}>
                  <th className="px-4 py-3 text-left font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.1em] text-ink-3">
                    Setting
                  </th>
                  <th className="px-4 py-3 text-left font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.1em] text-ink-3">
                    Pennsylvania median
                  </th>
                  <th className="px-4 py-3 text-left font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.1em] text-ink-3">
                    National median
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-paper-rule text-ink-2">
                <tr className="align-top">
                  <td className="px-4 py-3 font-medium text-ink">Assisted living community (private one-bedroom)</td>
                  <td className="px-4 py-3 font-[family-name:var(--font-mono)] text-[14px]">$76,218 a year (about $6,352 a month)</td>
                  <td className="px-4 py-3 font-[family-name:var(--font-mono)] text-[14px]">$74,400 a year</td>
                </tr>
                <tr className="align-top">
                  <td className="px-4 py-3 font-medium text-ink">Nursing home, semi-private room</td>
                  <td className="px-4 py-3 font-[family-name:var(--font-mono)] text-[14px]">$143,445 a year (about $11,954 a month)</td>
                  <td className="px-4 py-3 font-[family-name:var(--font-mono)] text-[14px]">$114,975 a year</td>
                </tr>
                <tr className="align-top">
                  <td className="px-4 py-3 font-medium text-ink">Nursing home, private room</td>
                  <td className="px-4 py-3 font-[family-name:var(--font-mono)] text-[14px]">$164,250 a year (about $13,688 a month)</td>
                  <td className="px-4 py-3 font-[family-name:var(--font-mono)] text-[14px]">$129,575 a year</td>
                </tr>
                <tr className="align-top">
                  <td className="px-4 py-3 font-medium text-ink">Adult day health care (five days a week)</td>
                  <td className="px-4 py-3 font-[family-name:var(--font-mono)] text-[14px]">$30,420 a year</td>
                  <td className="px-4 py-3 font-[family-name:var(--font-mono)] text-[14px]">$24,700 a year</td>
                </tr>
              </tbody>
            </table>
          </div>

          <p className="mt-3 text-[13px] text-ink-4 font-[family-name:var(--font-mono)]">
            Source: CareScout Cost of Care Survey 2025, Pennsylvania release (March 2026). Monthly
            figures are the annual median divided by 12.
          </p>

          <H2 id="what-drives-cost">What drives the cost difference</H2>
          <Prose>
            <p>Several things move a home&apos;s rate away from the state median:</p>
            <ul className="list-disc pl-5 space-y-2">
              <li>
                <strong className="font-medium text-ink">License type.</strong> Personal care homes
                are licensed under 55 Pa. Code Chapter 2600 and assisted living residences under
                Chapter 2800, which has its own building and service rules. Compare homes with the
                same license type first.
              </li>
              <li>
                <strong className="font-medium text-ink">Location.</strong> Rates differ by region.
                CareScout&apos;s online tool shows metro-area medians alongside the statewide figure.
              </li>
              <li>
                <strong className="font-medium text-ink">Room type.</strong> The survey figure is for a
                private one-bedroom. Shared rooms, where a home offers them, are priced differently.
              </li>
              <li>
                <strong className="font-medium text-ink">Care level.</strong> Many homes assess each
                resident and charge more as care needs rise. Ask how often reassessments happen and
                what each care level costs.
              </li>
              <li>
                <strong className="font-medium text-ink">Add-ons.</strong> Incontinence supplies,
                one-on-one hours, therapies, and transportation are often billed separately. Ask for
                the full fee schedule.
              </li>
            </ul>
          </Prose>

          <H2 id="medicaid">What Medicaid and SSI can pay</H2>
          <Prose>
            <p>
              <strong className="font-medium text-ink">Medicaid does not pay room and board in a
              personal care home or assisted living residence.</strong> Federal rules (42 CFR
              441.310) bar Medicaid home and community-based services from paying room and board, so
              the base rate is paid from the resident&apos;s income, savings, or long-term care
              insurance.
            </p>
            <p>
              <strong className="font-medium text-ink">Community HealthChoices</strong> can provide
              some services to eligible residents who live in a personal care home or an assisted
              living residence. PA DHS sets out how in its Community HealthChoices Operations Memo
              2018-02.
            </p>
            <p>
              <strong className="font-medium text-ink">SSI.</strong> Pennsylvania pays a state
              supplement to SSI recipients who live in a licensed personal care home. Not every home
              accepts SSI residents: in{" "}
              <a href={DHS_PCH_STATS_URL} className="text-teal underline underline-offset-2" rel="noopener">
                PA DHS&apos;s September 2026 statistical report
              </a>
              , 335 of 992 licensed personal care homes had at least one resident on SSI.
            </p>
            <p>
              <strong className="font-medium text-ink">LIFE</strong> (Living Independence for the
              Elderly) is Pennsylvania&apos;s PACE program for people 55 and older who meet a nursing
              facility level of care and live in a LIFE service area. Ask the local LIFE provider how
              it handles a move to a personal care home.
            </p>
            <p>
              Medicaid does pay for nursing home care for eligible residents. Pennsylvania nursing
              homes are listed separately on StarlynnCare with their CMS inspection records.
            </p>
          </Prose>

          <H2 id="inspection-vs-cost">Price is not a quality signal; read the inspection record</H2>
          <Prose>
            <p>
              A higher rate does not tell you how a home did on its last inspection. Each
              Pennsylvania profile on StarlynnCare lists the home&apos;s PA DHS inspections and the
              regulations cited, with links to the state&apos;s source.
            </p>
            <p>
              Read that record before you request a rate quote, and ask the home about any citation
              you see. A home&apos;s answer to a specific citation tells you more than its brochure.
            </p>
          </Prose>

          <H2 id="faq">Frequently asked questions</H2>
          <div className="space-y-8 mt-6">
            {FAQ_PAIRS.map(({ q, a }) => (
              <div key={q}>
                <h3 className="font-[family-name:var(--font-display)] font-normal text-[18px] leading-[1.25] text-ink mb-2">
                  {q}
                </h3>
                <p className="text-[16px] leading-[1.7] text-ink-2">{a}</p>
              </div>
            ))}
          </div>

          <DataFootnote
            source="CareScout Cost of Care Survey 2025, Pennsylvania release (March 2026); PA DHS personal care home statistical report, September 2026; PA DHS Community HealthChoices Operations Memo 2018-02; 42 CFR 441.310"
            refreshed={DATE_UPDATED}
          />

          <div className="mt-16 pt-8 border-t border-paper-rule">
            <p className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.12em] text-ink-4 mb-4">
              Continue reading
            </p>
            <div className="grid gap-4 sm:grid-cols-2">
              <Link
                href="/pennsylvania/what-is-a-personal-care-home"
                className="block rounded-lg border border-paper-rule bg-paper-2 px-5 py-4 hover:border-teal transition-colors"
              >
                <p className="font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.1em] text-rust mb-1">
                  Pennsylvania
                </p>
                <p className="font-[family-name:var(--font-display)] text-[16px] leading-[1.3] text-ink">
                  What is a personal care home in Pennsylvania?
                </p>
              </Link>
              <Link
                href="/pennsylvania/personal-care-home-vs-assisted-living"
                className="block rounded-lg border border-paper-rule bg-paper-2 px-5 py-4 hover:border-teal transition-colors"
              >
                <p className="font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.1em] text-rust mb-1">
                  Pennsylvania
                </p>
                <p className="font-[family-name:var(--font-display)] text-[16px] leading-[1.3] text-ink">
                  Personal care home vs. assisted living in Pennsylvania
                </p>
              </Link>
              <Link
                href="/pennsylvania/memory-care-vs-nursing-home"
                className="block rounded-lg border border-paper-rule bg-paper-2 px-5 py-4 hover:border-teal transition-colors"
              >
                <p className="font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.1em] text-rust mb-1">
                  Pennsylvania
                </p>
                <p className="font-[family-name:var(--font-display)] text-[16px] leading-[1.3] text-ink">
                  Memory care vs. nursing home in Pennsylvania
                </p>
              </Link>
              <Link
                href="/pennsylvania/facilities"
                className="block rounded-lg border border-paper-rule bg-paper-2 px-5 py-4 hover:border-teal transition-colors"
              >
                <p className="font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.1em] text-rust mb-1">
                  Pennsylvania
                </p>
                <p className="font-[family-name:var(--font-display)] text-[16px] leading-[1.3] text-ink">
                  Browse Pennsylvania homes and inspection records
                </p>
              </Link>
            </div>
            <Link
              href="/pennsylvania/guides"
              className="mt-4 inline-block text-[14px] text-teal hover:underline"
            >
              ← All Pennsylvania guides
            </Link>
          </div>
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
