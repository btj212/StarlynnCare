import type { Metadata } from "next";
import { JsonLd } from "@/components/seo/JsonLd";
import { ArticleLayout } from "@/components/insights/ArticleLayout";
import { BarChartSSR } from "@/components/insights/BarChartSSR";
import { PullStat } from "@/components/insights/PullStat";
import { SourceStamp } from "@/components/insights/SourceStamp";
import { DataFootnote } from "@/components/editorial/DataFootnote";
import {
  buildArticleSchema,
  buildBreadcrumbList,
  buildFaqSchemaFromPairs,
} from "@/lib/seo/schema";
import { canonicalFor } from "@/lib/seo/canonical";
import {
  loadCountyDeficiencyStats,
  PA_DATA_SOURCE,
  PA_DATA_WINDOW,
  PA_DATA_AS_OF,
} from "@/lib/data/pa/insights";

export const revalidate = 3600;

const PAGE_PATH = "/pennsylvania/insights/philadelphia-suburbs-worst-records";
const canonicalUrl = canonicalFor(PAGE_PATH);
const HEADLINE = "Chester and Montgomery county inspection records";
const TITLE = "Chester and Montgomery county inspection records";
const DESC = `Deficiency and immediate-jeopardy counts for Pennsylvania counties with 5 or more licensed facilities, from PA DHS OLTL. Data as of ${PA_DATA_AS_OF}.`;
const DATE_PUBLISHED = "2026-06-07";

/** Collar counties around Philadelphia — accented in the chart. */
const COLLAR_COUNTIES = new Set(["Chester", "Montgomery", "Bucks", "Delaware"]);

const FAQ_PAIRS = [
  {
    q: "What does this page show?",
    a: `County deficiency counts and immediate-jeopardy counts from PA DHS OLTL, for counties with 5 or more licensed facilities. The chart uses the published counts. Data as of ${PA_DATA_AS_OF}.`,
  },
  {
    q: "Why show a per-facility count?",
    a: "A county total grows with the number of facilities. The chart uses deficiencies per facility so a county with more homes is not shown as a raw total alone. Each home's inspection record is the source for the findings at that address.",
  },
  {
    q: "How do Chester County and Allegheny County appear?",
    a: "Each county's facility count, deficiency count, and immediate-jeopardy count come from the PA DHS records loaded on this page. The figures are those published counts.",
  },
  {
    q: "What is a collar county on this page?",
    a: "The collar counties — Chester, Montgomery, Bucks, and Delaware — are the four counties that border Philadelphia County. The chart highlights them so those four can be read next to the other counties in the same list.",
  },
];

export async function generateMetadata(): Promise<Metadata> {
  return {
    title: `${TITLE} | StarlynnCare`,
    description: DESC,
    alternates: { canonical: canonicalUrl },
    openGraph: {
      title: `${TITLE} | StarlynnCare`,
      description: DESC,
      url: canonicalUrl,
      type: "article",
    },
    twitter: {
      card: "summary_large_image",
      title: `${TITLE} | StarlynnCare`,
      description: DESC,
    },
  };
}

export default async function StoryBPage() {
  const countyStats = await loadCountyDeficiencyStats();

  const chartCounties = countyStats.slice(0, 10);

  const jsonLd = [
    buildArticleSchema({
      headline: HEADLINE,
      description: DESC,
      url: canonicalUrl,
      datePublished: DATE_PUBLISHED,
    }),
    buildBreadcrumbList([
      { name: "Home", url: canonicalFor("/") },
      { name: "Pennsylvania", url: canonicalFor("/pennsylvania") },
      { name: "PA insights", url: canonicalFor("/pennsylvania/insights") },
      { name: "Philadelphia suburbs inspection records", url: canonicalUrl },
    ]),
    buildFaqSchemaFromPairs(FAQ_PAIRS, canonicalUrl),
  ];

  // Find Allegheny for the comparison paragraph
  const allegheny = countyStats.find((c) => c.county === "Allegheny");
  const chester = countyStats.find((c) => c.county === "Chester");
  const montgomery = countyStats.find((c) => c.county === "Montgomery");

  const perFacility = (row: { ijTotal: number; facilities: number } | undefined) =>
    row && row.facilities > 0 ? (row.ijTotal / row.facilities).toFixed(1) : null;
  const chesterIjPerFac = perFacility(chester);
  const alleghenyIjPerFac = perFacility(allegheny);

  return (
    <>
      <JsonLd objects={jsonLd} />
      <ArticleLayout
        eyebrow="PA DHS OLTL inspection data · county comparison"
        headline={HEADLINE}
        dek={DESC}
        lastReviewed={DATE_PUBLISHED}
        canonicalUrl={canonicalUrl}
        heroImage={{
          src: "/illustrations/pa-insights/affluent-suburban-residence-empty.png",
          alt: "Illustrated grand brick suburban residence with manicured landscaping and dark, empty windows — representing affluent address and surface presentation that does not match the inspection record underneath",
        }}
        breadcrumbs={[
          { label: "Home", href: "/" },
          { label: "Pennsylvania", href: "/pennsylvania" },
          { label: "PA insights", href: "/pennsylvania/insights" },
          { label: "Philadelphia suburbs records", href: PAGE_PATH },
        ]}
        sources={
          <>
            <p>
              PA DHS OLTL Human Services Provider Directory — inspection and deficiency records
              for licensed Personal Care Homes and Assisted Living Residences.
            </p>
            <p>
              <a
                href="https://www.dhs.pa.gov/Services/Licensing/Pages/OLTL-Facility-Search.aspx"
                target="_blank"
                rel="noopener noreferrer"
                className="text-teal underline"
              >
                dhs.pa.gov — OLTL Facility Search
              </a>
            </p>
          </>
        }
      >
        {/* TL;DR box */}
        <aside className="rounded-lg border border-paper-rule bg-paper-2 px-5 py-6 text-[16px] leading-[1.7] text-ink-2 mb-12">
          <p className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.12em] text-rust mb-3">
            The short version
          </p>
          <ul className="list-disc pl-5 space-y-2.5">
            {chester ? (
              <li>
                Chester County: {chester.facilities} licensed facilities,{" "}
                <strong className="font-medium text-ink">
                  {chester.defPerFacility} deficiencies per facility
                </strong>
                {chesterIjPerFac ? `, ${chester.ijTotal} immediate-jeopardy findings (${chesterIjPerFac} per facility)` : ""}.
              </li>
            ) : null}
            {montgomery ? (
              <li>
                Montgomery County: {montgomery.facilities} licensed facilities, {montgomery.defPerFacility} deficiencies per facility.
              </li>
            ) : null}
            {allegheny && alleghenyIjPerFac ? (
              <li>
                Allegheny County: {allegheny.facilities} licensed facilities, {allegheny.ijTotal} immediate-jeopardy findings ({alleghenyIjPerFac} per facility).
              </li>
            ) : null}
            <li>
              The chart lists counties with 5 or more licensed facilities. Read each home&apos;s inspection record for the findings at that address.
            </li>
          </ul>
        </aside>

        {chester ? (
          <PullStat
            stat={`Chester County, PA: ${chester.defPerFacility} deficiencies per facility across ${chester.facilities} licensed facilities.`}
            context={`${PA_DATA_SOURCE} · data as of ${PA_DATA_AS_OF}`}
          />
        ) : null}

        {/* Chart */}
        <section aria-labelledby="chart-b-heading" className="my-10">
          <h2
            id="chart-b-heading"
            className="font-[family-name:var(--font-display)] font-normal text-[clamp(18px,2.5vw,26px)] leading-[1.15] tracking-[-0.01em] text-ink mb-4"
          >
            Deficiencies per facility — 10 PA counties with 5 or more facilities
          </h2>
          <div className="rounded-lg border border-paper-rule bg-paper-2 p-4 sm:p-6 overflow-x-auto">
            <BarChartSSR
              title="Deficiencies per facility — 10 PA counties with 5 or more facilities"
              description="Vertical bar chart showing deficiencies per facility for 10 Pennsylvania counties with 5 or more facilities, with Philadelphia collar counties highlighted."
              data={chartCounties.map((c) => ({
                label: c.county,
                value: c.defPerFacility,
                severe: COLLAR_COUNTIES.has(c.county),
                sub: `n=${c.facilities}`,
              }))}
              orientation="vertical"
              unit="avg deficiencies per facility"
              precision={1}
            />
          </div>
          <p className="mt-2 font-[family-name:var(--font-mono)] text-[11px] text-ink-4 tracking-[0.06em]">
            <span className="inline-block w-3 h-3 rounded-sm mr-1.5 align-middle" style={{ background: "var(--color-rust)" }} aria-hidden="true" />
            Philadelphia collar counties (Chester, Montgomery, Bucks, Delaware) highlighted in rust.
            n = publishable facilities per county.
          </p>
          <SourceStamp
            source={`${PA_DATA_SOURCE} · ${PA_DATA_WINDOW}`}
            asOf={PA_DATA_AS_OF}
            note="Counties with ≥5 publishable facilities only"
          />
        </section>

        <h2 className="font-[family-name:var(--font-display)] font-normal text-[clamp(22px,3vw,32px)] leading-[1.1] tracking-[-0.01em] text-ink mt-16 mb-5">
          Chester County and Allegheny County
        </h2>
        <div className="text-[16.5px] leading-[1.75] text-ink-2 max-w-[72ch] space-y-5">
          {allegheny && alleghenyIjPerFac ? (
            <p>
              Allegheny County has{" "}
              <strong className="font-medium text-ink">
                {allegheny.facilities} licensed facilities
              </strong>{" "}
              and{" "}
              <strong className="font-medium text-ink">
                {allegheny.ijTotal} immediate-jeopardy findings
              </strong>{" "}
              in the PA DHS records we hold since 2002 — {alleghenyIjPerFac} per facility.
            </p>
          ) : null}
          {chester && chesterIjPerFac ? (
            <p>
              Chester County has {chester.facilities} licensed facilities and {chester.ijTotal} immediate-jeopardy findings:{" "}
              <strong className="font-medium text-ink">{chesterIjPerFac} per facility</strong>.
            </p>
          ) : null}
          <p>
            Read each home&apos;s inspection record. A county figure is the published count for that county, not a description of every home in it.
          </p>
          <DataFootnote
            source={`${PA_DATA_SOURCE} · ${PA_DATA_WINDOW}`}
            refreshed={PA_DATA_AS_OF}
          />
        </div>

        <h2 className="font-[family-name:var(--font-display)] font-normal text-[clamp(22px,3vw,32px)] leading-[1.1] tracking-[-0.01em] text-ink mt-16 mb-5">
          What county data does and doesn&apos;t tell you
        </h2>
        <div className="text-[16.5px] leading-[1.75] text-ink-2 max-w-[72ch] space-y-5">
          <p>
            A county count is one number for many homes. The inspection record for a single home is on that home&apos;s page.
          </p>
          <p>
            The counts on this page come from PA DHS OLTL. County hub pages and facility profiles use the same records.
          </p>
        </div>

        {/* FAQ */}
        <section aria-labelledby="faq-heading" className="mt-16 pt-8 border-t border-paper-rule">
          <h2
            id="faq-heading"
            className="font-[family-name:var(--font-display)] font-normal text-[clamp(22px,3vw,32px)] leading-[1.1] tracking-[-0.01em] text-ink mb-8"
          >
            Frequently asked questions
          </h2>
          <div className="space-y-8">
            {FAQ_PAIRS.map((pair) => (
              <div key={pair.q}>
                <h3 className="font-[family-name:var(--font-display)] font-normal text-[18px] leading-[1.3] text-ink mb-3">
                  {pair.q}
                </h3>
                <p className="text-[16px] leading-[1.75] text-ink-2">{pair.a}</p>
              </div>
            ))}
          </div>
        </section>
      </ArticleLayout>
    </>
  );
}
