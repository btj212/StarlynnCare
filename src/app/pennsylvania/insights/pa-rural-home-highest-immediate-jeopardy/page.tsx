import type { Metadata } from "next";
import { JsonLd } from "@/components/seo/JsonLd";
import { ArticleLayout } from "@/components/insights/ArticleLayout";
import { buildArticleSchema, buildBreadcrumbList } from "@/lib/seo/schema";
import { canonicalFor } from "@/lib/seo/canonical";

export const revalidate = 3600;

const PAGE_PATH =
  "/pennsylvania/insights/pa-rural-home-highest-immediate-jeopardy";
const canonicalUrl = canonicalFor(PAGE_PATH);
const TITLE =
  "Penn Highlands Jefferson Manor, Brookville: PA DHS personal care home inspection records";
const DESC =
  "This page covers the PA DHS personal care home, license 40624, and a separate nursing home with the same name on that campus is licensed by PA DOH and not covered here.";
const DHS_REPORTS =
  "https://www.humanservices.dhs.pa.gov/HUMAN_SERVICE_PROVIDER_DIRECTORY/Home/AzureInspVioltnReprtSearchResults?id=40624&facilityName=PENN%20HIGHLANDS%20JEFFERSON%20MANOR%20P.%20C.";
const LAST_REVIEWED = "2026-12-04";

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
    twitter: { card: "summary_large_image", title: `${TITLE} | StarlynnCare`, description: DESC },
  };
}

export default function StoryAPage() {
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
  ];

  return (
    <>
      <JsonLd objects={jsonLd} />
      <ArticleLayout
        eyebrow="PA DHS personal care home · Brookville"
        headline={TITLE}
        dek={DESC}
        lastReviewed={LAST_REVIEWED}
        canonicalUrl={canonicalUrl}
        heroImage={{
          src: "/illustrations/pa-insights/rural-care-home-dusk-isolation.png",
          alt: "Illustrated care facility at dusk",
        }}
        breadcrumbs={[
          { label: "Home", href: "/" },
          { label: "Pennsylvania", href: "/pennsylvania" },
          { label: "PA insights", href: "/pennsylvania/insights" },
          { label: "Brookville personal care home", href: PAGE_PATH },
        ]}
        sources={
          <p>
            <a
              href={DHS_REPORTS}
              target="_blank"
              rel="noopener noreferrer"
              className="text-teal underline"
            >
              PA DHS inspection reports for license 40624
            </a>
          </p>
        }
      >
        <p className="text-[16.5px] leading-[1.75] text-ink-2 max-w-[72ch]">
          {DESC}{" "}
          <a
            href={DHS_REPORTS}
            target="_blank"
            rel="noopener noreferrer"
            className="text-teal underline underline-offset-2"
          >
            PA DHS inspection reports for license 40624
          </a>
          .
        </p>
      </ArticleLayout>
    </>
  );
}
