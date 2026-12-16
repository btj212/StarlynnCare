import type { Metadata } from "next";
import Link from "next/link";
import { SiteNav } from "@/components/site/SiteNav";
import { SiteFooter } from "@/components/site/SiteFooter";
import { GovernanceBar } from "@/components/site/GovernanceBar";
import { JsonLd } from "@/components/seo/JsonLd";
import { canonicalFor } from "@/lib/seo/canonical";
import { DataFootnote } from "@/components/editorial/DataFootnote";
import { AuthorByline } from "@/components/editorial/AuthorByline";
import { GuideFacilityModule } from "@/components/articles/GuideFacilityModule";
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

const PAGE_PATH = "/california/cost-by-city";
const canonicalUrl = canonicalFor(PAGE_PATH);
const TITLE = "Assisted Living and Memory Care Cost by California City (2025)";
const DESC =
  "CareScout's 2025 monthly medians for assisted living (residential care) and nursing homes in 24 California metro areas, from $4,605 in Napa to $10,495 in San Jose. Published figures, with the source.";
const DATE_PUBLISHED = "2026-05-03";
const DATE_UPDATED = "2026-12-15";

const FAQ_PAIRS: Array<{ q: string; a: string }> = [
  {
    q: "What does assisted living cost in California cities?",
    a: `CareScout's 2025 Cost of Care Survey reports a California median of ${formatUsd(CALIFORNIA_2025.assistedLivingMonthly)} a month for an assisted living community (residential care in California), private one-bedroom. Metro medians range from $4,605 in Napa to $10,495 in San Jose-Sunnyvale-Santa Clara. The national median is ${formatUsd(NATIONAL_2025.assistedLivingMonthly)}.`,
  },
  {
    q: "Is there a published median for memory care?",
    a: "No. CareScout's survey has no memory care category, and we know of no other published California memory care median. Dementia care in a residential care home is usually priced as a higher level of care on top of the base rate, so ask each home for its full rate sheet.",
  },
  {
    q: "Are these figures from StarlynnCare's database?",
    a: "No. Homes do not report prices to the state, so StarlynnCare has no price data of its own. These are CareScout's published medians, copied as published. A metro median can rest on a small number of homes, so treat it as a starting point, not a quote.",
  },
  {
    q: "How should I use this page with facility profiles?",
    a: "Use each home's CDSS inspection record on StarlynnCare to build a shortlist, then get written rates from the homes on it. Price never substitutes for the inspection record.",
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

export default function CaliforniaCostByCityPage() {
  const jsonLd = [
    buildArticleSchema({
      headline: TITLE,
      description: DESC,
      url: canonicalUrl,
      datePublished: DATE_PUBLISHED,
      dateModified: DATE_UPDATED,
    }),
    buildBreadcrumbList([
      { name: "Home", url: canonicalFor("/") },
      { name: "California", url: canonicalFor("/california") },
      { name: "Cost by city", url: canonicalUrl },
    ]),
    buildFaqSchemaFromPairs(FAQ_PAIRS, canonicalUrl),
  ];

  return (
    <>
      <JsonLd objects={jsonLd} />
      <GovernanceBar />
      <SiteNav stateSlug="california" />
      <main className="border-b border-paper-rule" style={{ background: "var(--color-paper)" }}>
        <article className="mx-auto max-w-[760px] px-6 py-14 md:px-8 md:py-20">
          <p className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.16em] text-rust">
            <Link href="/california/cost-guide" className="hover:text-teal">
              California costs
            </Link>{" "}
            · 2025 metro medians
          </p>
          <h1 className="mt-4 font-[family-name:var(--font-display)] font-normal text-[clamp(32px,4vw,48px)] leading-[1.05] tracking-[-0.02em] text-ink">
            {TITLE}
          </h1>
          <p className="mt-5 text-[17px] leading-relaxed text-ink-2 max-w-[62ch]">{DESC}</p>
          <AuthorByline lastReviewed={DATE_UPDATED} className="mt-8" />
          <GuideFacilityModule stateSlug="california" />

          <div className="mt-10 space-y-5 text-[16.5px] leading-[1.75] text-ink-2 max-w-[72ch]">
            <p>
              These are the 2025 medians CareScout published for every California metro area. A
              median is the middle rate reported for a private one-bedroom, not a quote for any one
              home. Homes bill a base rate plus care-level charges, so expect a home&apos;s full bill
              to differ.
            </p>
          </div>

          <div className="mt-10 overflow-x-auto rounded-lg border border-paper-rule">
            <table className="w-full text-[15px] leading-[1.55]">
              <thead>
                <tr style={{ background: "var(--color-paper-2)" }}>
                  <th className="px-4 py-3 text-left font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.1em] text-ink-3">
                    Metro area
                  </th>
                  <th className="px-4 py-3 text-right font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.1em] text-ink-3">
                    Assisted living / mo
                  </th>
                  <th className="px-4 py-3 text-right font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.1em] text-ink-3">
                    Nursing home, semi-private / mo
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-paper-rule text-ink-2">
                <tr className="align-top font-medium text-ink">
                  <td className="px-4 py-3">California (statewide)</td>
                  <td className="px-4 py-3 text-right font-[family-name:var(--font-mono)] text-[14px]">
                    {formatUsd(CALIFORNIA_2025.assistedLivingMonthly)}
                  </td>
                  <td className="px-4 py-3 text-right font-[family-name:var(--font-mono)] text-[14px]">
                    {formatUsd(CALIFORNIA_2025.nursingHomeSemiPrivateMonthly)}
                  </td>
                </tr>
                {CALIFORNIA_METROS_2025.map((m) => (
                  <tr key={m.area} className="align-top">
                    <td className="px-4 py-3">{m.area}</td>
                    <td className="px-4 py-3 text-right font-[family-name:var(--font-mono)] text-[14px]">
                      {formatUsd(m.assistedLivingMonthly)}
                    </td>
                    <td className="px-4 py-3 text-right font-[family-name:var(--font-mono)] text-[14px]">
                      {formatUsd(m.nursingHomeSemiPrivateMonthly)}
                    </td>
                  </tr>
                ))}
                <tr className="align-top text-ink-3">
                  <td className="px-4 py-3">United States</td>
                  <td className="px-4 py-3 text-right font-[family-name:var(--font-mono)] text-[14px]">
                    {formatUsd(NATIONAL_2025.assistedLivingMonthly)}
                  </td>
                  <td className="px-4 py-3 text-right font-[family-name:var(--font-mono)] text-[14px]">
                    {formatUsd(NATIONAL_2025.nursingHomeSemiPrivateMonthly)}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div className="mt-4">
            <DataFootnote
              source={`CareScout Cost of Care Survey 2025 (provider rates July to November 2025), ${CARESCOUT_2025_TOOL_URL}`}
              refreshed={CARESCOUT_2025_RETRIEVED}
              note="Assisted living is CareScout's assisted living community category, private one-bedroom; California calls these homes residential care. Not published means CareScout reported no median for that area."
            />
          </div>

          <H2 id="how-to-use">How to use these medians</H2>
          <div className="space-y-5 text-[16.5px] leading-[1.75] text-ink-2 max-w-[72ch]">
            <p>
              Start with the metro area where your family can realistically visit every week.
              Then open StarlynnCare county hubs, for example{" "}
              <Link href="/california/alameda-county" className="text-teal underline underline-offset-4">
                Alameda County
              </Link>
              ,{" "}
              <Link href="/california/los-angeles-county" className="text-teal underline underline-offset-4">
                Los Angeles County
              </Link>
              , or{" "}
              <Link href="/california/orange-county" className="text-teal underline underline-offset-4">
                Orange County
              </Link>
              , and read each home&apos;s inspection record before you start price conversations.
            </p>
            <p>
              For statewide financing context (Medicare vs Medi-Cal limits, ALW caveats), pair this page with{" "}
              <Link href="/california/cost-guide" className="text-teal underline underline-offset-4">
                What memory care actually costs in California
              </Link>
              .
            </p>
          </div>

          <H2 id="faq">Questions families ask first</H2>
          <dl className="space-y-8 mt-8">
            {FAQ_PAIRS.map((f) => (
              <div key={f.q}>
                <dt className="font-[family-name:var(--font-display)] text-[19px] text-ink">{f.q}</dt>
                <dd className="mt-2 text-[16px] leading-relaxed text-ink-2">{f.a}</dd>
              </div>
            ))}
          </dl>
        </article>
      </main>
      <SiteFooter />
    </>
  );
}
