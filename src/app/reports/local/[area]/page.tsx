import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { GovernanceBar } from "@/components/site/GovernanceBar";
import { SiteNav } from "@/components/site/SiteNav";
import { SiteFooter } from "@/components/site/SiteFooter";
import { JsonLd } from "@/components/seo/JsonLd";
import { canonicalFor } from "@/lib/seo/canonical";
import { buildBreadcrumbList } from "@/lib/seo/schema";
import { LOCAL_REPORTS, getLocalReport } from "@/lib/content/reports/local";
import { CitationBars, Findings, HomeName, PairCard, SameComplaint, VisitDots, rankInWords } from "./_Graphics";

export const dynamicParams = false;

type Params = { params: Promise<{ area: string }> };

export function generateStaticParams() {
  return LOCAL_REPORTS.map((r) => ({ area: r.slug }));
}

export async function generateMetadata({ params }: Params): Promise<Metadata> {
  const report = getLocalReport((await params).area);
  if (!report) return {};
  const url = canonicalFor(`/reports/local/${report.slug}`);
  return {
    title: report.metaTitle,
    description: report.description,
    alternates: { canonical: url },
    openGraph: {
      title: report.metaTitle,
      description: report.description,
      url,
      type: "article",
      images: [{ url: "/og-default.png", width: 1200, height: 630, alt: "StarlynnCare" }],
    },
    twitter: {
      card: "summary_large_image",
      title: report.metaTitle,
      description: report.description,
      images: ["/og-default.png"],
    },
  };
}

/** The state's public page for one home. It lists every report by date. */
const statePage = (license: string) => `https://www.ccld.dss.ca.gov/carefacilitysearch/FacDetail/${license}`;

const WRAP = "mx-auto max-w-[1120px] px-5 sm:px-8 md:px-10";
const LINK = "text-teal underline underline-offset-4 hover:text-teal-deep";
const DISPLAY =
  "m-0 font-[family-name:var(--font-display)] font-normal leading-[1.06] tracking-[-0.015em]";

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
      <h2 id={id} className={`${DISPLAY} text-[clamp(31px,4.4vw,48px)] text-ink`}>
        {title}
      </h2>
      {children ? (
        <p className="mt-4 text-[17px] leading-[1.6] text-ink-2 sm:text-[18px]">{children}</p>
      ) : null}
    </div>
  );
}

export default async function LocalReportPage({ params }: Params) {
  const report = getLocalReport((await params).area);
  if (!report) notFound();

  const url = canonicalFor(`/reports/local/${report.slug}`);
  const byCitations = [...report.homes].sort((a, b) => b.citations - a.citations);

  return (
    <>
      <JsonLd
        objects={[
          buildBreadcrumbList([
            { name: "Home", url: canonicalFor("/") },
            { name: "Research", url: canonicalFor("/research") },
            { name: `${report.area} inspections`, url },
          ]),
        ]}
      />
      <GovernanceBar />
      <SiteNav countStateCode="CA" ctaHref="/california" ctaLabel="California memory care facilities" />

      <main className="bg-paper">
        {/* ── The two homes ───────────────────────────────────────────────── */}
        <header className={`${WRAP} pb-20 pt-10 md:pb-28 md:pt-14`}>
          <nav className="flex flex-wrap items-center gap-2 text-[13px] text-ink-3" aria-label="Breadcrumb">
            <Link href="/" className="hover:text-teal">
              Home
            </Link>
            <span aria-hidden>›</span>
            <Link href="/research" className="hover:text-teal">
              Research
            </Link>
            <span aria-hidden>›</span>
            <span>{report.area} inspections</span>
          </nav>

          <h1 className="m-0 mt-10 max-w-[21ch] font-[family-name:var(--font-display)] text-[clamp(40px,6.4vw,76px)] font-normal leading-[1] tracking-[-0.022em] text-ink md:mt-14">
            {report.headline[0]} <span className="text-rust">{report.headline[1]}</span> {report.headline[2]}
          </h1>
          <p className="mt-7 max-w-[58ch] text-[18px] leading-[1.6] text-ink-2">{report.dek}</p>
          <p className="mt-5 text-[14px] leading-[1.6] text-ink-3">
            StarlynnCare Research. State records read {report.checkedLabel}.{" "}
            <a href="#limits" className={LINK}>
              Method and limits
            </a>
          </p>

          <div className="mt-12 grid gap-5 md:mt-14 md:grid-cols-2 md:gap-6">
            <PairCard home={report.cited} homes={report.homes} />
            <PairCard home={report.clear} homes={report.homes} />
          </div>
        </header>

        {/* ── One complaint, two results ──────────────────────────────────── */}
        {report.sameComplaint ? (
          <section className="bg-paper-2 py-20 md:py-28" aria-labelledby="same">
            <div className={WRAP}>
              <SectionTitle id="same" title={report.sameComplaint.title}>
                {report.sameComplaint.intro}
              </SectionTitle>
              <SameComplaint cited={report.sameComplaint.cited} clear={report.sameComplaint.clear} />
            </div>
          </section>
        ) : null}

        {/* ── The cited home ──────────────────────────────────────────────── */}
        <section className="py-20 md:py-28" aria-labelledby="cited">
          <div className={`${WRAP} grid gap-10 lg:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)] lg:gap-20`}>
            <SectionTitle id="cited" title={report.citedFindings.title}>
              {report.citedFindings.intro}
            </SectionTitle>
            <Findings findings={report.citedFindings.findings} tone="cited" />
          </div>
        </section>

        {/* ── The home with few or no citations ──────────────────────────────────── */}
        <section className="bg-paper-2 py-20 md:py-28" aria-labelledby="clear">
          <div className={`${WRAP} grid gap-10 lg:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)] lg:gap-20`}>
            <SectionTitle id="clear" title={report.clearRecord.title}>
              {report.clearRecord.intro}
            </SectionTitle>
            <div>
              <VisitDots groups={report.clearRecord.visitGroups} />
              <div className="mt-10">
                <Findings findings={report.clearRecord.findings} tone="clear" />
              </div>
            </div>
          </div>
        </section>

        {/* ── Every large home ────────────────────────────────────────────── */}
        <section className="py-20 md:py-28" aria-labelledby="homes">
          <div className={WRAP}>
            <SectionTitle id="homes" title={report.homesTitle}>
              {report.homesIntro}
            </SectionTitle>
            <CitationBars homes={byCitations} />
          </div>
        </section>

        {/* ── Other homes ─────────────────────────────────────────────────── */}
        {report.others.length ? (
          <section className="bg-paper-2 py-20 md:py-28" aria-labelledby="others">
            <div className={WRAP}>
              <SectionTitle id="others" title={report.othersTitle} />
              <div className="mt-10 grid items-start gap-5 md:mt-12 lg:grid-cols-2 lg:gap-6">
                {report.others.map(({ home, note, findings }) => (
                  <article
                    key={home.license}
                    className="rounded-[22px] border border-clearing-rule-2 bg-clearing-card p-7 shadow-[var(--shadow-card)] sm:p-9"
                  >
                    <h3 className={`${DISPLAY} text-[30px] text-ink`}>
                      <HomeName home={home} />
                    </h3>
                    <p className="mt-3 text-[15px] leading-[1.55] text-ink-3">
                      <span className="font-semibold text-rust">{home.citations} citations</span>, the {rankInWords(home, report.homes)}.{" "}
                      {home.beds} beds, {home.visits} visits. {note}
                    </p>
                    <div className="mt-7">
                      <Findings findings={findings} tone="cited" />
                    </div>
                  </article>
                ))}
              </div>
            </div>
          </section>
        ) : null}

        {/* ── Limits ──────────────────────────────────────────────────────── */}
        <section className="py-20 md:py-28" aria-labelledby="limits">
          <div className={WRAP}>
            <SectionTitle id="limits" title="Method and limits" />
            <div className="mt-10 grid gap-x-14 gap-y-9 md:mt-12 md:grid-cols-2">
              {report.limits.map((item) => (
                <div key={item.title} className="border-t border-clearing-rule-2 pt-5">
                  <h3 className="m-0 text-[17px] font-semibold leading-[1.35] text-ink">{item.title}</h3>
                  <p className="mt-2 text-[15.5px] leading-[1.65] text-ink-2">{item.text}</p>
                </div>
              ))}
            </div>
            <div className="mt-12 border-t border-clearing-rule-2 pt-5">
              <h3 className="m-0 text-[17px] font-semibold leading-[1.35] text-ink">Check a record</h3>
              <p className="mt-2 max-w-[72ch] text-[15.5px] leading-[1.65] text-ink-2">
                Each license number opens the state’s page for that home, where the reports are listed by date.
              </p>
              <ul className="m-0 mt-4 grid list-none gap-x-14 p-0 text-[14.5px] text-ink-2 md:grid-cols-2">
                {report.homes.map((home) => (
                  <li
                    key={home.license}
                    className="flex justify-between gap-4 border-b border-clearing-rule-2 py-2.5"
                  >
                    <span>{home.name}</span>
                    <a
                      href={statePage(home.license)}
                      target="_blank"
                      rel="noopener noreferrer"
                      aria-label={`State page for ${home.name}, license ${home.license}`}
                      className={`font-[family-name:var(--font-mono)] text-[13px] ${LINK}`}
                    >
                      {home.license}
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </section>
      </main>

      <SiteFooter />
    </>
  );
}
