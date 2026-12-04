import type { Metadata } from "next";
import { JsonLd } from "@/components/seo/JsonLd";
import { ArticleLayout } from "@/components/insights/ArticleLayout";
import {
  buildArticleSchema,
  buildBreadcrumbList,
  buildFaqSchemaFromPairs,
} from "@/lib/seo/schema";
import { canonicalFor } from "@/lib/seo/canonical";

export const revalidate = 3600;

const PAGE_PATH = "/pennsylvania/insights/bigger-not-safer";
const canonicalUrl = canonicalFor(PAGE_PATH);
const TITLE = "Facility size and PA DHS inspection records";
const DESC =
  "PA DHS cites a personal care home under 55 Pa Code Chapter 2600 and an assisted living residence under Chapter 2800. Each citation names a regulation section. Those citations are on the home's profile. Bed count is not that record.";
const LAST_REVIEWED = "2026-12-04";

const FAQ_PAIRS = [
  {
    q: "How does PA DHS cite a personal care home?",
    a: "By regulation section under 55 Pa Code Chapter 2600. An assisted living residence is cited under Chapter 2800. The home's profile lists the sections from the DHS record.",
  },
  {
    q: "What does bed count tell you?",
    a: "How many beds the home is licensed for. The inspection record is the list of citations on the home's profile.",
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

export default function StoryCPage() {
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
        eyebrow="PA DHS OLTL · facility size"
        headline={TITLE}
        dek={DESC}
        lastReviewed={LAST_REVIEWED}
        canonicalUrl={canonicalUrl}
        heroImage={{
          src: "/illustrations/pa-insights/large-facility-scale-lone-figure.png",
          alt: "Illustrated large building with rows of windows and one figure in the courtyard",
        }}
        breadcrumbs={[
          { label: "Home", href: "/" },
          { label: "Pennsylvania", href: "/pennsylvania" },
          { label: "PA insights", href: "/pennsylvania/insights" },
          { label: "Facility size", href: PAGE_PATH },
        ]}
        sources={
          <p>
            PA DHS OLTL Human Services Provider Directory — inspection records for licensed personal care homes and assisted living residences. A citation names a section of 55 Pa Code.
          </p>
        }
      >
        <div className="text-[16.5px] leading-[1.75] text-ink-2 max-w-[72ch] space-y-5">
          <p>
            Pennsylvania DHS writes each citation against a regulation section. A personal care home is cited under 55 Pa Code Chapter 2600. An assisted living residence is cited under Chapter 2800.
          </p>
          <p>
            The profile for a home lists those citations. Bed count says how large the building is. It does not stand in for the sections DHS cited.
          </p>
        </div>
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
