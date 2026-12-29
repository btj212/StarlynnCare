import type { Metadata } from "next";
import Link from "next/link";
import { GovernanceBar } from "@/components/site/GovernanceBar";
import { SiteNav } from "@/components/site/SiteNav";
import { SiteFooter } from "@/components/site/SiteFooter";
import { JsonLd } from "@/components/seo/JsonLd";
import { canonicalFor } from "@/lib/seo/canonical";
import {
  buildArticleSchema,
  buildBreadcrumbList,
} from "@/lib/seo/schema";
import {
  CHECKED_RECORDS,
  COVERED_COUNTIES,
  REPORT_COUNTS,
  REPORT_DATES,
} from "@/lib/content/reports/california-rcfe-repeat-citations-2026";
import {
  CheckedRecords,
  OneInEight,
  RuleBars,
  ShareBySize,
  VisitsBySize,
} from "./_Graphics";
import { ReportWatchCapture } from "./_WatchCapture";
import { LOCAL_REPORTS } from "@/lib/content/reports/local";
import { LocalReportList } from "@/components/research/LocalReportList";

// ─── Metadata ─────────────────────────────────────────────────────────────────

const PAGE_PATH = "/reports/california-rcfe-repeat-citations-2026";
const canonicalUrl = canonicalFor(PAGE_PATH);
const TITLE =
  "About 1 in 8 assisted living homes in 22 California counties was cited twice within 12 months under the same rule";
const META_TITLE = "Repeat State Citations at California Assisted Living Homes | StarlynnCare";
const DESC =
  "656 of 5,245 assisted living homes in 22 California counties were cited twice within 12 months under the same rule. State records, 2022 to 2026.";

export const metadata: Metadata = {
  title: META_TITLE,
  description: DESC,
  alternates: { canonical: canonicalUrl },
  openGraph: {
    title: META_TITLE,
    description: DESC,
    url: canonicalUrl,
    type: "article",
    images: [{ url: "/og-default.png", width: 1200, height: 630, alt: "StarlynnCare" }],
  },
  twitter: {
    card: "summary_large_image",
    title: META_TITLE,
    description: DESC,
    images: ["/og-default.png"],
  },
};

const jsonLd = [
  buildArticleSchema({
    headline: TITLE,
    description: DESC,
    url: canonicalUrl,
    datePublished: REPORT_DATES.published,
    dateModified: REPORT_DATES.updated,
    // Remove once Rebecca has read the December 2026 numbers.
    reviewPending: true,
  }),
  buildBreadcrumbList([
    { name: "Home", url: canonicalFor("/") },
    { name: "Research", url: canonicalFor("/research") },
    { name: "California repeat citations", url: canonicalUrl },
  ]),
];

const STATE_SEARCH_URL = "https://www.ccld.dss.ca.gov/carefacilitysearch/";
const REPEAT_LAW_URL =
  "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=HSC&sectionNum=1569.49.";

const num = (n: number) => n.toLocaleString("en-US");
const CHECKED_DATES = CHECKED_RECORDS.reduce((sum, record) => sum + record.dates.length, 0);

// ─── Layout helpers ───────────────────────────────────────────────────────────

const WRAP = "mx-auto max-w-[1120px] px-5 sm:px-8 md:px-10";
const LINK = "text-teal underline underline-offset-4 hover:text-teal-deep";

function SectionTitle({
  id,
  title,
  children,
}: {
  id: string;
  title: string;
  children?: React.ReactNode;
}) {
  return (
    <div className="max-w-[720px]">
      <h2
        id={id}
        className="m-0 font-[family-name:var(--font-display)] text-[clamp(31px,4.4vw,48px)] font-normal leading-[1.06] tracking-[-0.015em] text-ink"
      >
        {title}
      </h2>
      {children ? (
        <p className="mt-4 text-[17px] leading-[1.6] text-ink-2 sm:text-[18px]">{children}</p>
      ) : null}
    </div>
  );
}

function Fact({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="border-t border-clearing-rule-2 pt-5">
      <h3 className="m-0 text-[17px] font-semibold leading-[1.35] text-ink">{title}</h3>
      <p className="mt-2 text-[15.5px] leading-[1.65] text-ink-2">{children}</p>
    </div>
  );
}

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function CARCFERepeatCitationsPage() {
  return (
    <>
      <JsonLd objects={jsonLd} />
      <GovernanceBar />
      <SiteNav countStateCode="CA" ctaHref="/california" ctaLabel="California facilities" />

      <main className="bg-paper">
        {/* ── Finding ─────────────────────────────────────────────────────── */}
        <header className={`${WRAP} pb-20 pt-10 sm:pb-24 md:pb-28 md:pt-14`}>
          <nav className="flex flex-wrap items-center gap-2 text-[13px] text-ink-3" aria-label="Breadcrumb">
            <Link href="/" className="hover:text-teal">
              Home
            </Link>
            <span aria-hidden>›</span>
            <Link href="/research" className="hover:text-teal">
              Research
            </Link>
            <span aria-hidden>›</span>
            <span>California repeat citations</span>
          </nav>

          <div className="mt-10 grid items-center gap-12 md:mt-14 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,0.85fr)] lg:gap-16">
            <div>
              <h1 className="m-0 font-[family-name:var(--font-display)] text-[clamp(38px,5.4vw,62px)] font-normal leading-[1.04] tracking-[-0.022em] text-ink">
                About <span className="whitespace-nowrap text-rust">1 in 8</span> assisted living homes in {REPORT_COUNTS.counties} California
                counties was cited twice within 12 months under the same rule
              </h1>
              <p className="mt-7 max-w-[56ch] text-[18px] leading-[1.6] text-ink-2">
                The count covers state inspections of {num(REPORT_COUNTS.homes)} licensed homes in{" "}
                {REPORT_COUNTS.counties} of California’s {REPORT_COUNTS.stateCounties} counties, from{" "}
                {REPORT_DATES.windowStart} to {REPORT_DATES.windowEnd}.
              </p>
              <p className="mt-6 text-[14px] leading-[1.6] text-ink-3">
                StarlynnCare Research. Updated {REPORT_DATES.updatedLabel}.{" "}
                <a href="#method" className={LINK}>
                  Method and limits
                </a>
              </p>
            </div>
            <OneInEight />
          </div>
        </header>

        {/* ── Size ────────────────────────────────────────────────────────── */}
        <section className="bg-paper-2 py-20 md:py-28" aria-labelledby="size">
          <div className={WRAP}>
            <SectionTitle id="size" title="Homes cited twice under the same rule, by size">
              About 3 in 10 homes with 50 or more beds were cited twice within 12 months. Homes with 50 or
              more beds had a median of {REPORT_COUNTS.medianVisitsLarge} inspection dates. Homes with fewer had{" "}
              {REPORT_COUNTS.medianVisitsSmall}.
            </SectionTitle>
            <div className="mt-10 grid gap-5 md:mt-12 md:grid-cols-2 md:gap-6">
              <ShareBySize />
              <VisitsBySize />
            </div>
          </div>
        </section>

        {/* ── Rules ───────────────────────────────────────────────────────── */}
        <section className="py-20 md:py-28" aria-labelledby="rules">
          <div className={`${WRAP} grid gap-12 lg:grid-cols-[minmax(0,0.85fr)_minmax(0,1.15fr)] lg:gap-20`}>
            <SectionTitle id="rules" title="Rules with the most homes cited twice">
              Number of homes cited twice within 12 months under each rule. At homes with 50 or more beds, help
              with taking medications ranks second. Some homes appear under more than one rule.
            </SectionTitle>
            <RuleBars />
          </div>
        </section>

        {/* ── Records ─────────────────────────────────────────────────────── */}
        <section className="bg-paper-2 py-20 md:py-28" aria-labelledby="records">
          <div className={WRAP}>
            <SectionTitle id="records" title="Four homes with repeat citations">
              Each dot is a date the state cited the home under the rule shown. We checked all {CHECKED_DATES}{" "}
              dates on the state’s licensing site.
            </SectionTitle>
            <div className="mt-10 md:mt-12">
              <CheckedRecords />
            </div>
          </div>
        </section>

        {/* ── Law ─────────────────────────────────────────────────────────── */}
        <section className="bg-teal-deep py-20 text-paper md:py-24" aria-labelledby="law">
          <div className={`${WRAP} grid items-center gap-8 md:grid-cols-[auto_minmax(0,1fr)] md:gap-16`}>
            <p className="m-0 text-[clamp(84px,14vw,152px)] font-semibold leading-[0.9] tracking-[-0.05em]">$250</p>
            <div className="max-w-[560px]">
              <h2
                id="law"
                className="m-0 font-[family-name:var(--font-display)] text-[clamp(28px,3.6vw,38px)] font-normal leading-[1.1] text-paper"
              >
                California law on repeat violations
              </h2>
              <p className="mt-4 text-[17px] leading-[1.65] text-paper/85">
                California defines a repeat violation as one within 12 months of an earlier violation of the same
                numbered rule. The law says the state “shall assess an immediate civil penalty” of $250 for each, or
                $1,000 for some serious violations, plus $100 for each day it continues.
                Our count uses the same 12 months.{" "}
                <a
                  href={REPEAT_LAW_URL}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-paper underline underline-offset-4 hover:text-white"
                >
                  Health and Safety Code 1569.49
                </a>
              </p>
            </div>
          </div>
        </section>

        {/* ── Method and limits ───────────────────────────────────────────── */}
        <section className="py-20 md:py-28" aria-labelledby="method">
          <div className={WRAP}>
            <SectionTitle id="method" title="Method and limits" />
            <div className="mt-10 grid gap-x-14 gap-y-9 md:mt-12 md:grid-cols-2">
              <Fact title="How we counted">
                A home counts if the state cited it on two dates, no more than 12 months apart, under the same
                rule number. Citations that share a complaint number or repeat the same finding text count once.
                So does a finding the state issued again in a corrected or replacement report. Homes cited more
                than twice are included.
              </Fact>
              <Fact title="How we checked the count">
                We picked {REPORT_COUNTS.sampleChecked} homes at random from our first count of{" "}
                {REPORT_COUNTS.sampleDrawnFrom} and read both reports for each on the state’s site. All{" "}
                {REPORT_COUNTS.sampleHeld} met the test. For two of them, the first pair included a dismissed citation
                or a replaced report, and another pair met it. A later check of the full list found four homes counted
                because the state issued one finding twice. We removed them, which leaves {REPORT_COUNTS.citedTwice}.
              </Fact>
              <Fact title="What a citation is">
                A citation is a licensing inspector’s finding on the day of a visit. Homes can appeal. In some
                pairs, the second citation covers an event from before the first, or the same problem still open.
                Some rules are broad, and two citations under one rule can describe different problems. The count
                does not measure harm to residents or conditions at a home today.
              </Fact>
              <Fact title="What the records do not show">
                Our records do not show which citations were dismissed or appealed, so the count can include some.{" "}
                {num(REPORT_COUNTS.rowsWithoutRule)}{" "}
                citations have no rule number and are not in the count. The{" "}
                <a href={STATE_SEARCH_URL} target="_blank" rel="noopener noreferrer" className={LINK}>
                  state’s licensing site
                </a>{" "}
                has the state’s own record for each home.
              </Fact>
              <Fact title="Counties covered">
                The records cover {REPORT_COUNTS.counties} of {REPORT_COUNTS.stateCounties} counties, and the count
                is not a statewide figure. The counties are{" "}
                {COVERED_COUNTIES.slice(0, -1).join(", ")} and {COVERED_COUNTIES[COVERED_COUNTIES.length - 1]}.
                Each home is counted in the county of its address. Imperial and San Bernardino have one home each. Some
                cities are missing, San Jose and Concord among them. Fresno and Kern are among the{" "}
                {REPORT_COUNTS.stateCounties - REPORT_COUNTS.counties} counties with none.
              </Fact>
              <Fact title="Changes from the May 2026 version">
                The May version covered 484 homes, with a larger share of large homes. It counted homes cited under the
                same rule on three or more visits: 63 homes, about 1 in 8. The same test today gives 292 of{" "}
                {num(REPORT_COUNTS.homes)}, about 1 in 18. The May version described one rule as privacy. That rule
                covers care by enough qualified staff. This version leaves out the yearly trend, because our 2021
                records are incomplete, and the operator comparison, which used a few homes per company.
              </Fact>
            </div>
          </div>
        </section>

        {/* ── Local reports ───────────────────────────────────────────────── */}
        <section className="bg-paper-2 py-20 md:py-28" aria-labelledby="local">
          <div className={WRAP}>
            <SectionTitle id="local" title={`State citations at homes in ${LOCAL_REPORTS.length} California areas`}>
              These reports give the state’s total for each home, which includes citations that are not repeats.
            </SectionTitle>
            <div className="mt-10 md:mt-12">
              <LocalReportList />
            </div>
          </div>
        </section>

        {/* ── Next step ───────────────────────────────────────────────────── */}
        <section className="border-t border-clearing-rule-2 py-16 md:py-20">
          <div className={`${WRAP} grid gap-12 md:grid-cols-2 md:gap-16`}>
            <div>
              <h2 className="m-0 font-[family-name:var(--font-display)] text-[30px] font-normal leading-[1.1] text-ink">
                Look up a home
              </h2>
              <p className="mt-3 max-w-[44ch] text-[16px] leading-[1.6] text-ink-2">
                See the inspections we have on file for any home we cover in California.
              </p>
              <Link
                href="/california"
                className="mt-6 inline-block rounded-full bg-teal px-6 py-3 text-[15px] font-semibold text-white no-underline transition-colors hover:bg-teal-deep"
              >
                Browse California homes
              </Link>
            </div>
            <div>
              <h2 className="m-0 font-[family-name:var(--font-display)] text-[30px] font-normal leading-[1.1] text-ink">
                Get the next update
              </h2>
              <p className="mb-6 mt-3 max-w-[44ch] text-[16px] leading-[1.6] text-ink-2">
                We’ll email you when this report is updated.
              </p>
              <ReportWatchCapture />
            </div>
          </div>
        </section>
      </main>

      <SiteFooter />
    </>
  );
}
