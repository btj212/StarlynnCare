import type { Metadata } from "next";
import Link from "next/link";
import { JsonLd } from "@/components/seo/JsonLd";
import { ArticleLayout } from "@/components/insights/ArticleLayout";
import {
  buildArticleSchema,
  buildBreadcrumbList,
  buildFaqSchemaFromPairs,
} from "@/lib/seo/schema";
import { canonicalFor } from "@/lib/seo/canonical";

export const revalidate = 3600;

const PAGE_PATH = "/pennsylvania/insights/philadelphia-suburbs-worst-records";
const canonicalUrl = canonicalFor(PAGE_PATH);
const TITLE = "Chester and Montgomery county inspection records";
const DESC =
  "An index of PA DHS personal care home inspection records for Chester County and Montgomery County. Each home's record is on its own profile.";
const LAST_REVIEWED = "2026-12-04";

const COUNTIES = [
  {
    name: "Chester County",
    hub: "/pennsylvania/chester-county",
    list: "/pennsylvania/chester-county/facilities",
  },
  {
    name: "Montgomery County",
    hub: "/pennsylvania/montgomery-county",
    list: "/pennsylvania/montgomery-county/facilities",
  },
] as const;

const FAQ_PAIRS = [
  {
    q: "What does this page list?",
    a: "Links to the Chester County and Montgomery County pages. Each licensed home has its own profile, and that profile links to the PA DHS inspection record.",
  },
  {
    q: "Where is a single home's record?",
    a: "On that home's profile. This page does not combine the county's homes into one figure.",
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

export default function StoryBPage() {
  const jsonLd = [
    buildArticleSchema({
      headline: TITLE,
      description: DESC,
      url: canonicalUrl,
      datePublished: LAST_REVIEWED,
    }),
    buildBreadcrumbList([
      { name: "Home", url: canonicalFor("/") },
      { name: "Pennsylvania", url: canonicalFor("/pennsylvania") },
      { name: "PA insights", url: canonicalFor("/pennsylvania/insights") },
      { name: TITLE, url: canonicalUrl },
    ]),
    buildFaqSchemaFromPairs(FAQ_PAIRS, canonicalUrl),
  ];

  return (
    <>
      <JsonLd objects={jsonLd} />
      <ArticleLayout
        eyebrow="PA DHS personal care homes · county records"
        headline={TITLE}
        dek={DESC}
        lastReviewed={LAST_REVIEWED}
        canonicalUrl={canonicalUrl}
        heroImage={{
          src: "/illustrations/pa-insights/affluent-suburban-residence-empty.png",
          alt: "Illustrated brick residence with a lawn and dark windows",
        }}
        breadcrumbs={[
          { label: "Home", href: "/" },
          { label: "Pennsylvania", href: "/pennsylvania" },
          { label: "PA insights", href: "/pennsylvania/insights" },
          { label: "Chester and Montgomery records", href: PAGE_PATH },
        ]}
        sources={
          <p>
            PA DHS OLTL Human Services Provider Directory — inspection records for licensed personal care homes.
          </p>
        }
      >
        <p className="text-[16.5px] leading-[1.75] text-ink-2 max-w-[72ch] mb-10">
          {DESC}
        </p>
        <ul className="space-y-8 max-w-[72ch]">
          {COUNTIES.map((county) => (
            <li key={county.hub}>
              <h2 className="font-[family-name:var(--font-display)] font-normal text-[clamp(22px,3vw,32px)] leading-[1.1] text-ink mb-3">
                {county.name}
              </h2>
              <p className="text-[16.5px] leading-[1.75] text-ink-2">
                <Link href={county.hub} className="text-teal underline underline-offset-2">
                  {county.name} page
                </Link>
                {" · "}
                <Link href={county.list} className="text-teal underline underline-offset-2">
                  homes in {county.name}
                </Link>
                . The list links to each home's profile.
              </p>
            </li>
          ))}
        </ul>
        <section aria-labelledby="faq-heading" className="mt-16 pt-8 border-t border-paper-rule">
          <h2
            id="faq-heading"
            className="font-[family-name:var(--font-display)] font-normal text-[clamp(22px,3vw,32px)] leading-[1.1] text-ink mb-8"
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
