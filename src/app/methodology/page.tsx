import { liveOnlineStates } from "@/lib/states/online";
import type { Metadata } from "next";
import Link from "next/link";
import { SiteNav } from "@/components/site/SiteNav";
import { SiteFooter } from "@/components/site/SiteFooter";
import { JsonLd } from "@/components/seo/JsonLd";
import { canonicalFor } from "@/lib/seo/canonical";
import { GOVERNANCE_24_WORDS } from "@/lib/seo/governance";
import { buildBreadcrumbList, buildFaqSchemaFromPairs, buildWebPageWithReviewer } from "@/lib/seo/schema";
import { loadStateMemoryCareStats, type StateMemoryCareStats } from "@/lib/data/stateMemoryCareStats";
import { tryPublicSupabaseClient } from "@/lib/supabase/server";
import { COVERED_STATES } from "@/lib/states";

export const revalidate = 3600;

const METHODOLOGY_PATH = "/methodology";
const methodologyCanonical = canonicalFor(METHODOLOGY_PATH);
const EFFECTIVE = "December 2026";
const PAGE_TITLE = "How StarlynnCare reads inspection records";
const methodologyDesc =
  "How a StarlynnCare profile uses state inspection records: the citation count, three measured figures against a similar-size peer median, and when the page says No peer comparison. This is not a license lookup.";

export const metadata: Metadata = {
  title: `${PAGE_TITLE} | StarlynnCare`,
  description: methodologyDesc,
  alternates: { canonical: methodologyCanonical },
  openGraph: {
    title: `${PAGE_TITLE} | StarlynnCare`,
    description: methodologyDesc,
    url: methodologyCanonical,
    type: "article",
    images: [{ url: "/og-default.png", width: 1200, height: 630, alt: "StarlynnCare" }],
  },
  twitter: {
    card: "summary_large_image",
    title: PAGE_TITLE,
    description: methodologyDesc,
    images: ["/og-default.png"],
  },
};

function Section({
  id,
  title,
  children,
}: {
  id: string;
  title: string;
  children: React.ReactNode;
}) {
  return (
    <section className="mt-12" aria-labelledby={id}>
      <h2
        id={id}
        className="font-[family-name:var(--font-serif)] text-2xl font-semibold text-navy"
      >
        {title}
      </h2>
      <div className="mt-4 space-y-4 text-base leading-relaxed text-slate">
        {children}
      </div>
    </section>
  );
}

function MetricCard({
  label,
  what,
  when,
}: {
  label: string;
  what: string;
  when: string;
}) {
  return (
    <div className="rounded-lg border border-sc-border bg-white px-5 py-5 shadow-card space-y-3">
      <p className="text-sm font-bold uppercase tracking-wide text-navy">{label}</p>
      <div className="grid gap-1 text-sm">
        <p>
          <span className="font-semibold text-ink">What it is: </span>
          <span className="text-slate">{what}</span>
        </p>
        <p>
          <span className="font-semibold text-ink">When it is shown: </span>
          <span className="text-slate">{when}</span>
        </p>
      </div>
    </div>
  );
}

function publishedCount(stats: StateMemoryCareStats | null, code: string): number | null {
  const row = stats?.rows.find((item) => item.code === code);
  return row ? row.published : null;
}

export default async function MethodologyPage() {
  const supabase = tryPublicSupabaseClient();
  const coverageStats = supabase ? await loadStateMemoryCareStats(supabase) : null;
  const publishedTotal = coverageStats
    ? coverageStats.rows.reduce((sum, row) => sum + row.published, 0)
    : null;
  const statesWithHomes = coverageStats
    ? coverageStats.rows.filter((row) => row.published > 0).length
    : null;
  const methodologyFaqs = [
    {
      q: "How does a StarlynnCare profile use inspection records?",
      a: "A profile uses the state's inspection record. It shows the citation count over the stated window, the source agency, and three measured figures when both the home's number and a similar-size peer median exist: weighted citations per bed, repeat deficiencies as a share of total, and deficiencies per inspection. The page says No peer comparison when a figure is missing. A comparison needs at least 10 homes.",
    },
    {
      q: "Does StarlynnCare combine the figures into one number?",
      a: "No. The profile does not combine the figures into one number or a star rating. It shows the citation count and each measured figure on its own, next to the peer median when both numbers exist.",
    },
    {
      q: "Where does the inspection data come from?",
      a: "The records on a profile come from official state licensing portals (CDSS, Oregon DHS, DSHS, MDH, HHSC, PA DHS, ADHS, DLBC, IDPH, DHSS, CDPHE, and CMS Care Compare). This page explains what a profile prints from those records. To look up a specific license or inspection report, start at that state's hub — for example Pennsylvania personal care home license search, or California, Washington, and the other covered states.",
    },
    {
      q: "Can I look up a facility license on this page?",
      a: "No. /methodology explains how a profile uses the records we already hold. It is not a license search. Use the state hub for that state (Pennsylvania, California, Washington, and the others listed below) and the official regulator lookup linked from that hub.",
    },
  ];
  const methodologyJsonLd = [
    buildBreadcrumbList([
      { name: "Home", url: canonicalFor("/") },
      { name: "Methodology", url: methodologyCanonical },
    ]),
    buildWebPageWithReviewer({
      name: PAGE_TITLE,
      url: methodologyCanonical,
      description: methodologyDesc,
    }),
    buildFaqSchemaFromPairs(methodologyFaqs, methodologyCanonical),
  ];

  return (
    <>
      <JsonLd objects={methodologyJsonLd} />
      <SiteNav national />
      <main className="border-b border-sc-border bg-warm-white">
        <article className="mx-auto max-w-[760px] px-6 py-14 md:px-8 md:py-20">
          <p className="text-xs font-medium uppercase tracking-[0.2em] text-muted">
            <Link href="/" className="hover:text-teal">
              StarlynnCare
            </Link>{" "}
            · Methodology
          </p>

          <h1 className="mt-4 font-[family-name:var(--font-serif)] text-4xl font-semibold tracking-tight text-navy md:text-[2.75rem] md:leading-tight">
            How we read inspection records
          </h1>
          <p className="mt-4 text-lg leading-relaxed text-slate">
            This page describes what a profile shows, not a license lookup.
            Every number on StarlynnCare comes from an official state inspection
            record. We do not invent data. A profile
            shows the citation count over the stated window, the source agency,
            and three measured figures against a similar-size peer median when
            both numbers exist.
          </p>
          <aside className="mt-6 rounded-lg border border-paper-rule bg-paper-2 px-5 py-5">
            <p className="font-[family-name:var(--font-sans)] text-[12px] font-semibold uppercase tracking-[0.12em] text-teal">
              Looking up a license or inspection?
            </p>
            <p className="mt-2 text-[16px] leading-relaxed text-ink-2">
              Start on the state hub. That page links to the official regulator
              search and to the homes we publish.
            </p>
            <ul className="mt-3 flex flex-wrap gap-2">
              {COVERED_STATES.map((state) => (
                <li key={state.code}>
                  <Link
                    href={`/${state.slug}`}
                    className="inline-flex rounded-full border border-paper-rule bg-paper px-3 py-1.5 text-[13px] text-ink-2 hover:border-teal/40 hover:text-teal"
                  >
                    {state.name}
                  </Link>
                </li>
              ))}
            </ul>
          </aside>
          <p className="mt-3 text-sm text-muted">
            Looking for the short version of what a profile shows?{" "}
            <Link href="/memory-care-facility-ratings" className="text-teal underline underline-offset-4">
              Memory care facility ratings, explained →
            </Link>
          </p>
          <p className="mt-3 text-[14px] font-[family-name:var(--font-mono)] text-muted">
            Last updated {EFFECTIVE}
          </p>

          <section
            id="no-paid-placement"
            className="mt-8 rounded-lg border border-teal/25 bg-teal-light/40 px-5 py-4 text-sm leading-relaxed text-slate"
            aria-label="Editorial independence"
          >
            <p className="font-semibold text-navy">Editorial independence</p>
            <p className="mt-2">{GOVERNANCE_24_WORDS}</p>
            <p className="mt-3">
              <Link
                href="/data"
                className="font-medium text-teal underline-offset-2 hover:underline"
              >
                Dataset overview →
              </Link>
            </p>
          </section>

          {/* ── Sources ── */}
          <Section id="sources-heading" title="Primary data sources">
            <p>
              Facility licensing, inspection, and complaint data are drawn from
              official public records published by each state&rsquo;s licensing authority.
              Each source provides a facility roster and per-facility inspection
              reports — including visit dates, deficiency citations, inspector
              narratives, and complaint outcomes, where available.
            </p>
            <div className="overflow-x-auto">
              <table className="w-full text-sm border-collapse mt-2">
                <thead>
                  <tr className="border-b border-sc-border">
                    <th className="text-left py-2 pr-4 font-semibold text-ink whitespace-nowrap">State</th>
                    <th className="text-left py-2 pr-4 font-semibold text-ink">Licensing body</th>
                    <th className="text-left py-2 font-semibold text-ink">Sources</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-sc-border/50 text-slate">
                  <tr>
                    <td className="py-2.5 pr-4 font-medium text-ink align-top">CA</td>
                    <td className="py-2.5 pr-4 align-top">CDSS Community Care Licensing Division — Residential Care Facilities for the Elderly (RCFEs)</td>
                    <td className="py-2.5 align-top">CDSS CKAN Open Data (roster); CDSS Transparency Portal (inspection reports, citations)</td>
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium text-ink align-top">OR</td>
                    <td className="py-2.5 pr-4 align-top">Oregon DHS Long-Term Care Licensing — Residential Care Facilities, Memory Care Communities</td>
                    <td className="py-2.5 align-top">OregonDHS LTC public facility directory and inspection records</td>
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium text-ink align-top">WA</td>
                    <td className="py-2.5 pr-4 align-top">DSHS Aging and Long-Term Support Administration (ALTSA) — Adult Family Homes and Assisted Living Facilities</td>
                    <td className="py-2.5 align-top">DSHS BH-Forms public inspection reports; DSHS facility directory</td>
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium text-ink align-top">MN</td>
                    <td className="py-2.5 pr-4 align-top">Minnesota Department of Health (MDH) / Assisted Living Licensure and Certification (ALRC) — ALDC and assisted living facilities</td>
                    <td className="py-2.5 align-top">MDH inspection findings; ALRC public licensing records</td>
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium text-ink align-top">TX</td>
                    <td className="py-2.5 pr-4 align-top">Texas HHSC — Assisted Living Facilities (Type A, B, C)</td>
                    <td className="py-2.5 align-top">HHSC inspection visit file (public records request)</td>
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium text-ink align-top">UT</td>
                    <td className="py-2.5 pr-4 align-top">Utah DHHS Division of Licensing and Background Checks (DLBC) — Type I &amp; II assisted living and nursing care facilities</td>
                    <td className="py-2.5 align-top">DLBC public facility roster; R432-270 inspection records</td>
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium text-ink align-top">IL</td>
                    <td className="py-2.5 pr-4 align-top">Illinois Dept. of Public Health (IDPH) — Assisted Living and Shared Housing Establishments</td>
                    <td className="py-2.5 align-top">IDPH LLCS public facility lookup (active roster and the Alzheimer&rsquo;s Special Care Program field); IDPH FOIA visit file for citations</td>
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium text-ink align-top">PA</td>
                    <td className="py-2.5 pr-4 align-top">PA Dept. of Human Services (DHS) OLTL — Personal Care Homes (PCH) and Assisted Living Residences (ALR)</td>
                    <td className="py-2.5 align-top">PA DHS inspection PDFs; OLTL provider directory</td>
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium text-ink align-top">AZ</td>
                    <td className="py-2.5 pr-4 align-top">ADHS Bureau of Residential Facilities Licensing (BRFL) — Assisted Living Homes (ALH) and Assisted Living Centers (ALC), Directed Care level</td>
                    <td className="py-2.5 align-top">ADHS ArcGIS Open Data Hub (directory); AZ Care Check Aura API (inspection records). ADHS confirmed via public records response (Jun 2026): facilities with a Directed Care license are automatically authorized for memory care services.</td>
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium text-ink align-top">MO</td>
                    <td className="py-2.5 pr-4 align-top">Missouri DHSS Section for Long-Term Care Regulation — Assisted Living Facilities (ALF, ALF**) and Residential Care Facilities (RCF, RCF*) meeting the §198.510 Alzheimer&rsquo;s SCU Disclosure or ALF** non-self-evacuation authorization</td>
                    <td className="py-2.5 align-top">data.mo.gov Socrata fenu-sipv LTC Directory (facility roster); DHSS FOIA records (inspection/deficiency data, 2018–2026)</td>
                  </tr>
                  <tr>
                    <td className="py-2.5 pr-4 font-medium text-ink align-top">CO</td>
                    <td className="py-2.5 pr-4 align-top">Colorado Department of Public Health and Environment — assisted living residences under 6 CCR 1011-1 Chapter 7; CMS Care Compare for nursing homes</td>
                    <td className="py-2.5 align-top">CDPHE health-facilities directory; CDPHE records file; CMS Provider Information. CDPHE does not publish a facility-level memory-care roster.</td>
                  </tr>
                  {liveOnlineStates().map((state) => (
                    <tr key={state.code}>
                      <td className="py-2.5 pr-4 font-medium text-ink align-top">{state.code}</td>
                      <td className="py-2.5 pr-4 align-top">{state.agencyLong}: {state.homeTypes.toLowerCase()}</td>
                      <td className="py-2.5 align-top">{state.recordNote}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p>
              Data is refreshed via automated scrapers; production runs target a{" "}
              <strong className="font-medium text-ink">weekly cadence</strong> on CI/CD schedules,
              with each facility row reflecting its latest successful ingest.
              See also the <Link href="/data" className="font-medium text-teal underline underline-offset-4 hover:underline">dataset page</Link>.
            </p>
          </Section>

          {/* ── Coverage ── */}
          <Section id="coverage-heading" title="Current coverage">
            <p>
              {publishedTotal != null && statesWithHomes != null ? (
                <>
                  StarlynnCare currently publishes{" "}
                  <strong>
                    {publishedTotal.toLocaleString()} facilities across {statesWithHomes} states
                  </strong>
                  . The counts below are published homes in the live directory.
                </>
              ) : (
                <>
                  Published counts are on the{" "}
                  <Link href="/data" className="font-medium text-teal underline underline-offset-4 hover:underline">
                    dataset page
                  </Link>
                  .
                </>
              )}
            </p>
            <ul className="list-disc pl-5 space-y-1 text-sm">
              <li><span className="font-medium text-ink">California</span> — {publishedCount(coverageStats, "CA")?.toLocaleString() ?? "licensed"} published RCFEs and related licensed homes in selected counties (not statewide; San Francisco is not yet listed). Memory care is a label on a home, not a listing requirement.</li>
              <li><span className="font-medium text-ink">Arizona</span> — {publishedCount(coverageStats, "AZ")?.toLocaleString() ?? "Directed Care"} published homes. ADHS confirmed Directed Care authorizes memory care (public records, Jun 2026).</li>
              <li><span className="font-medium text-ink">Minnesota</span> — {publishedCount(coverageStats, "MN")?.toLocaleString() ?? "licensed"} published assisted living facilities (AL and ALDC). ALDC is the dementia-care license and is labeled when MDH records it.</li>
              <li><span className="font-medium text-ink">Oregon</span> — {publishedCount(coverageStats, "OR")?.toLocaleString() ?? "licensed"} published assisted living, residential care, and adult foster homes. A Memory Care Endorsement is labeled when DHS records it.</li>
              <li><span className="font-medium text-ink">Washington</span> — {publishedCount(coverageStats, "WA")?.toLocaleString() ?? "licensed"} published assisted living facilities and adult family homes. A Specialized Dementia Care contract is labeled when DSHS records it; it is not required for listing. Some listed homes have no inspection on file yet.</li>
              <li><span className="font-medium text-ink">Pennsylvania</span> — {publishedCount(coverageStats, "PA")?.toLocaleString() ?? "designated"} published personal care homes, assisted living residences, and nursing homes. Special Care is labeled when DHS records it.</li>
              <li><span className="font-medium text-ink">Utah</span> — {publishedCount(coverageStats, "UT")?.toLocaleString() ?? "licensed"} published Type I and II assisted living and nursing care facilities.</li>
              <li><span className="font-medium text-ink">Illinois</span> — {publishedCount(coverageStats, "IL")?.toLocaleString() ?? "published"} published homes. The Alzheimer&rsquo;s Special Care Program field is on the public LLCS lookup. Citations come from the IDPH visit file.</li>
              <li><span className="font-medium text-ink">Missouri</span> — {publishedCount(coverageStats, "MO")?.toLocaleString() ?? "published"} published assisted living and residential care homes, from the DHSS directory and FOIA records. An Alzheimer&rsquo;s special care disclosure is labeled when DHSS records it.</li>
              <li><span className="font-medium text-ink">Texas</span> — {publishedCount(coverageStats, "TX")?.toLocaleString() ?? "licensed"} published assisted living homes (Type A, B and C licenses). Visits come from HHSC&rsquo;s visit history file, January 2020 to October 2026. It gives the rule and the severity of each citation, not what the inspector wrote. Alzheimer certification is labeled when HHSC&rsquo;s directory lists it.</li>
              <li><span className="font-medium text-ink">Colorado</span> — {publishedCount(coverageStats, "CO")?.toLocaleString() ?? "published"} published homes. Assisted living records are CDPHE. Nursing homes are CMS. CDPHE does not publish a facility-level memory-care roster.</li>
              {liveOnlineStates().map((state) => (
                <li key={state.code}><span className="font-medium text-ink">{state.name}</span>: {publishedCount(coverageStats, state.code)?.toLocaleString() ?? "published"} published homes ({state.homeTypes.toLowerCase()}). {state.recordNote} {state.caveats.join(" ")}</li>
              ))}
            </ul>
            <p>
              Listed homes are licensed facilities that pass the listing rules.
              An inspection on file is not required. Some live pages, including
              Washington adult family homes, have no inspection record yet.
              Facilities missing key data fields are held back until the next ingest
              run resolves them.
            </p>
            <p className="text-sm text-muted">
              Peer medians are recomputed as coverage expands. A median can change
              as more homes are added in that state.
            </p>
          </Section>

          {/* ── How we organize facilities ── */}
          <Section id="organization-heading" title="How we organize facilities">
            <p>
              The following applies to{" "}
              <strong className="font-medium text-ink">California</strong>{" "}
              facilities; analogous capacity and dementia-care distinctions exist
              in other states, with state-specific thresholds and regulatory designations.
              California&rsquo;s RCFE licensing regulations create two natural axes for
              organizing facilities that we use on every California city and county listing page.
            </p>

            <p className="font-semibold text-ink">Axis 1 — Capacity tier</p>
            <p>
              The ≤6-bed threshold in{" "}
              <a
                href="https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=HSC&sectionNum=1569.2."
                className="font-medium text-teal underline-offset-4 hover:underline"
                target="_blank"
                rel="noopener noreferrer"
              >
                HSC §1569.2
              </a>{" "}
              is the regulatory line that separates residential board-and-care
              homes from larger facilities:
            </p>
            <ul className="list-disc pl-5 space-y-1 text-sm">
              <li>
                <span className="font-medium text-ink">≤ 6 beds (&ldquo;small&rdquo;)</span> —
                Typically a single-family home converted to care use. Owner-operated.
                These facilities receive fewer routine CDSS inspections by design, so
                a short inspection history does not mean a good track record — it
                means less inspector attention. We hide them by default and offer a
                &ldquo;Show small care homes&rdquo; toggle.
              </li>
              <li>
                <span className="font-medium text-ink">7–49 beds (&ldquo;medium&rdquo;)</span> —
                Small to medium freestanding RCFEs. Subject to CDSS annual inspection
                cycle and all Title 22 requirements.
              </li>
              <li>
                <span className="font-medium text-ink">50+ beds (&ldquo;large&rdquo;)</span> —
                Community-style facilities, often purpose-built buildings operated by
                regional or national chains. Typically have a dedicated memory-care wing.
              </li>
            </ul>
            <p>
              Those three labels are the size filters on city and county lists: ≤ 6 beds, 7–49 beds, and 50+ beds. They are not the peer-comparison groups.
            </p>
            <p>
              Peer comparison uses licensed bed count in these bands: ≤ 6, 7–24,
              25–60, 61–100, and 101+ beds, with facilities without a reported
              licensed bed count grouped separately. A home is compared only with
              homes in the same state and the same band.
            </p>

            <p className="font-semibold text-ink">Axis 2 — Memory-care designation</p>
            <p>
              California{" "}
              <a
                href="https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?lawCode=HSC&sectionNum=1569.627."
                className="font-medium text-teal underline-offset-4 hover:underline"
                target="_blank"
                rel="noopener noreferrer"
              >
                HSC §1569.627
              </a>{" "}
              requires any RCFE that advertises or promotes special care, special
              programming, or a special environment for persons with dementia to
              disclose the special features of its program in the plan of operation
              filed with CDSS. This filing is the canonical regulatory signal that
              a facility is operating a dementia program — better than relying on
              what the facility puts on its own website.
            </p>
            <p>
              A California home is labeled memory care when the state file supports
              it: a CDSS dementia-care disclosure under HSC §1569.627 (including
              client type 983, RCFE / Dementia), or a citation under Title 22
              §87705 or §87706. A name keyword is not a state file and does not
              set the label.
            </p>

            <p>
              City lists show every publishable licensed home. Memory care is a
              tag on the home&rsquo;s card, not a filter that hides the rest of the
              list. The &ldquo;Show small care homes (≤6 beds)&rdquo; toggle on each page
              reveals the smaller board-and-care segment for families who want it.
            </p>
          </Section>

          {/* ── Three figures ── */}
          <Section id="metrics-heading" title="The three figures">
            <p>
              When a profile has a peer comparison, it prints three measured
              figures. Each line names the source agency and the window in
              months. The usual window is 36 months. A lower weighted-citation
              figure means fewer citations per bed.
            </p>
            <div className="space-y-4 mt-2">
              <MetricCard
                label="Weighted citations per bed"
                what="The profile labels this Severity. The number is weighted citations per bed."
                when="Shown next to the similar-size peer median when both numbers exist and at least 10 homes are in the cohort. Otherwise the page says No peer comparison."
              />
              <MetricCard
                label="Repeat share"
                what="Repeat deficiencies as a share of total."
                when="Shown next to the same peer median when both numbers exist and at least 10 homes are in the cohort. Otherwise the page says No peer comparison."
              />
              <MetricCard
                label="Deficiencies per inspection"
                what="The profile labels this Frequency. Frequency divides total citations in the 36-month window by all visits and inspections in that window, including complaint investigations. A citation that was later corrected still counts in that 36-month window."
                when="Shown next to the same peer median when both numbers exist and at least 10 homes are in the cohort. Otherwise the page says No peer comparison."
              />
            </div>
          </Section>

          <Section id="tiers-heading" title="When there is no peer comparison">
            <p>
              A comparison needs at least 10 homes. Below that, the profile
              does not print a peer median. When a figure is missing, the page
              says No peer comparison. The inspection record is still on the page.
            </p>
          </Section>

          <Section id="no-composite-heading" title="The figures stay separate">
            <p>
              The profile does not combine these figures into one number or a
              star rating. One serious finding and many smaller findings are
              different records. A single number would hide that. The page
              shows the citation count and each measured figure on its own.
            </p>
          </Section>

          {/* ── Limitations ── */}
          <Section id="limitations-heading" title="Limitations and disclaimers">
            <ul className="list-disc pl-5 space-y-2 text-sm">
              <li>
                Inspection records reflect conditions at the time of a specific
                visit. They are not a real-time assessment of today&rsquo;s care quality.
              </li>
              <li>
                Facilities that have improved since a citation was issued will
                still show that citation. Corrective action dates are shown where
                available.
              </li>
              <li>
                A peer median is shown only when at least 10 homes are in the
                cohort and both numbers exist. The median can change as more
                homes are added. A missing figure is labeled No peer comparison.
              </li>
              <li>
                StarlynnCare is an information resource, not a licensed placement
                agency or healthcare provider. Nothing on this site constitutes
                medical or legal advice. Always tour facilities, speak with staff,
                and consult a licensed care advisor before making placement decisions.
              </li>
            </ul>
          </Section>

          <div className="mt-14 border-t border-sc-border pt-8 text-sm text-muted">
            <p>
              Questions about methodology or data errors?{" "}
              <a
                href="mailto:hello@starlynncare.com"
                className="font-medium text-teal underline-offset-4 hover:underline"
              >
                hello@starlynncare.com
              </a>
            </p>
          </div>
        </article>
      </main>
      <SiteFooter />
    </>
  );
}
