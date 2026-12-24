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
  buildDatasetSchema,
} from "@/lib/seo/schema";
import {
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

// ─── Metadata ─────────────────────────────────────────────────────────────────

const PAGE_PATH = "/reports/california-rcfe-repeat-citations-2026";
const canonicalUrl = canonicalFor(PAGE_PATH);
const TITLE =
  "About 1 in 8 assisted living homes was cited twice within 12 months under the same rule";
const META_TITLE = "California Repeat Citations: About 1 in 8 Homes | StarlynnCare";
const DESC =
  "660 of 5,245 assisted living homes in 20 California counties were cited twice within 12 months under the same rule. State records, 2022 to 2026.";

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
  buildDatasetSchema({
    pageUrl: canonicalUrl,
    methodologyUrl: canonicalFor("/methodology"),
  }),
];

const STATE_SEARCH_URL = "https://www.ccld.dss.ca.gov/carefacilitysearch/";
const REPEAT_LAW_URL =
  "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=HSC&sectionNum=1569.49.";

const num = (n: number) => n.toLocaleString("en-US");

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
      <SiteNav countStateCode="CA" ctaHref="/california" ctaLabel="California memory care facilities" />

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
              <h1 className="m-0 font-[family-name:var(--font-display)] text-[clamp(40px,6.2vw,72px)] font-normal leading-[1] tracking-[-0.022em] text-ink">
                About <span className="whitespace-nowrap text-rust">1 in 8</span> assisted living homes was
                cited twice within 12 months under the same rule
              </h1>
              <p className="mt-7 max-w-[56ch] text-[18px] leading-[1.6] text-ink-2">
                We read state inspection records for {num(REPORT_COUNTS.homes)} licensed homes in{" "}
                {REPORT_COUNTS.counties} of California’s {REPORT_COUNTS.stateCounties} counties, from{" "}
                {REPORT_DATES.windowStart} to {REPORT_DATES.windowEnd}.
              </p>
              <p className="mt-6 text-[14px] leading-[1.6] text-ink-3">
                StarlynnCare Research. Updated {REPORT_DATES.updatedLabel}.{" "}
                <a href="#method" className={LINK}>
                  How we counted
                </a>
              </p>
            </div>
            <OneInEight />
          </div>
        </header>

        {/* ── Size ────────────────────────────────────────────────────────── */}
        <section className="bg-paper-2 py-20 md:py-28" aria-labelledby="size">
          <div className={WRAP}>
            <SectionTitle id="size" title="At larger homes, it is about 3 in 10">
              Larger homes are also inspected far more often, so read these two charts together.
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
            <SectionTitle id="rules" title="Upkeep comes up most. Medication is close behind at larger homes.">
              Homes cited twice within 12 months, by rule. At homes with 50 or more beds, help with taking
              medications ranks second. A home can appear under more than one rule.
            </SectionTitle>
            <RuleBars />
          </div>
        </section>

        {/* ── Records ─────────────────────────────────────────────────────── */}
        <section className="bg-paper-2 py-20 md:py-28" aria-labelledby="records">
          <div className={WRAP}>
            <SectionTitle id="records" title="Four records, one dot for each date">
              We opened every report behind these dots on the state’s licensing site. Each dot is a date the
              state cited that home under one rule.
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
                Why we count 12 months
              </h2>
              <p className="mt-4 text-[17px] leading-[1.65] text-paper/85">
                California law defines a repeat violation as one within 12 months of an earlier violation of the
                same numbered rule. It says the state “shall assess an immediate civil penalty” of $250 for each.{" "}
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
            <SectionTitle id="method" title="How we counted, and what it can’t tell you" />
            <div className="mt-10 grid gap-x-14 gap-y-9 md:mt-12 md:grid-cols-2">
              <Fact title="What counts">
                Two citations on different dates, no more than 12 months apart, at the same home, under the same
                rule number. Citations that share a complaint number or repeat the same finding text count once.
              </Fact>
              <Fact title="A citation twice is not proof of a problem twice">
                Sometimes the second citation covers something that happened before the first, or one problem
                still open. Some rules are broad, so two citations can describe different problems.
              </Fact>
              <Fact title="How we tested it">
                We drew {REPORT_COUNTS.sampleChecked} of the {REPORT_COUNTS.citedTwice} homes at random and read
                both reports for each on the state’s site. All {REPORT_COUNTS.sampleHeld} had a pair that held. In
                two of them the first pair failed, because a citation was dismissed or a report was replaced, and
                another pair held.
              </Fact>
              <Fact title="What our records miss">
                They do not show when the state dismisses a citation or when an appeal is open.{" "}
                {num(REPORT_COUNTS.rowsWithoutRule)} citations have no rule number in our records and are left
                out. Check any home on the{" "}
                <a href={STATE_SEARCH_URL} target="_blank" rel="noopener noreferrer" className={LINK}>
                  state’s licensing site
                </a>{" "}
                before you rely on it.
              </Fact>
              <Fact title="Where the homes are">
                {COVERED_COUNTIES.slice(0, -1).join(", ")} and {COVERED_COUNTIES[COVERED_COUNTIES.length - 1]}{" "}
                counties. Santa Clara County does not include San Jose, and Placer County is one home. We have no
                homes in the other {REPORT_COUNTS.stateCounties - REPORT_COUNTS.counties} counties, including
                Fresno, Kern and San Bernardino, so this is not a statewide figure.
              </Fact>
              <Fact title="What a citation is">
                A licensing inspector’s finding on the day of a visit. The home can appeal it. It does not show
                that a resident was harmed, or what the home is like today.
              </Fact>
            </div>

            <div className="mt-14 rounded-[22px] bg-paper-2 p-7 sm:p-9">
              <h3 className="m-0 text-[17px] font-semibold text-ink">What changed from the May 2026 version</h3>
              <p className="mt-3 max-w-[78ch] text-[15.5px] leading-[1.65] text-ink-2">
                The first version covered 484 homes and counted the same rule cited on three or more visits. It
                found 63 homes, also about 1 in 8, but on a smaller set that leaned toward larger homes. On that
                older test, today’s figure is 291 of {num(REPORT_COUNTS.homes)} homes, about 1 in 18. Do not
                compare the two. We also corrected one rule we had described as privacy, which is about care by
                enough qualified staff. The yearly trend is gone because our 2021 records are partial, and the operator
                comparison is gone because it rested on a handful of homes per company.
              </p>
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
                See every inspection we hold for a California home.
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
                One email when we update this report.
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
