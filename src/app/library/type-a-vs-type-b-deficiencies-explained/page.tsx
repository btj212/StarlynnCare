import type { Metadata } from "next";
import Link from "next/link";
import { SiteNav } from "@/components/site/SiteNav";
import { SiteFooter } from "@/components/site/SiteFooter";
import { GovernanceBar } from "@/components/site/GovernanceBar";
import { JsonLd } from "@/components/seo/JsonLd";
import { canonicalFor } from "@/lib/seo/canonical";
import { AuthorByline } from "@/components/editorial/AuthorByline";
import { GuideFacilityModule } from "@/components/articles/GuideFacilityModule";
import {
  buildArticleSchema,
  buildBreadcrumbList,
  buildFaqSchemaFromPairs,
} from "@/lib/seo/schema";
import { DataFootnote } from "@/components/editorial/DataFootnote";
import { LibraryCta } from "@/components/editorial/LibraryCta";
import { LibraryOfferCta } from "@/components/library/LibraryOfferCta";
import { GuideAnswer } from "@/components/editorial/GuideAnswer";

const PAGE_PATH = "/library/type-a-vs-type-b-deficiencies-explained";
const canonicalUrl = canonicalFor(PAGE_PATH);
const TITLE = "Type A vs Type B RCFE Citations in California";
const DESC =
  "On a California RCFE inspection report, Type A means an immediate risk to health, safety, or personal rights. Type B is every other violation that did not meet that test.";
const DATE_PUBLISHED = "2026-05-02";
const DATE_UPDATED = "2026-12-21";
const DIRECT_ANSWER =
  "On a California RCFE inspection report, a Type A citation means CDSS found an immediate risk to residents' health, safety, or personal rights. A Type B citation is every other violation that did not meet that test. Type A is more severe. The home must submit a Type A corrective plan within 48 hours.";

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
    images: ["/og-default.png"],
  },
};

const FAQ_PAIRS: Array<{ q: string; a: string }> = [
  {
    q: "What is a Type A deficiency in a California memory care facility?",
    a: "A Type A deficiency is cited when California CDSS inspectors determine that a violation 'presents an immediate risk to the health, safety, or personal rights of the clients in care' (Title 22, California Code of Regulations; CDSS form LIC 809). Type A findings require the facility to submit a corrective action plan within 48 hours and trigger the highest civil penalty tier.",
  },
  {
    q: "What is a Type B deficiency in a California RCFE?",
    a: "A Type B deficiency covers all other violations that do not rise to the level of immediate jeopardy. They represent real regulatory failures — inadequate records, missing staff training documentation, improperly stored medications — but inspectors determined that residents were not in immediate danger at the time of the visit.",
  },
  {
    q: "Which is worse, Type A or Type B?",
    a: "Type A is more severe. It signals that inspectors found conditions posing an immediate risk to residents. That said, repeated Type B citations in the same regulatory domain (such as medication management or dementia care training) can be equally revealing about systemic quality problems at a facility.",
  },
];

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
    { name: "Library", url: canonicalFor("/library") },
    { name: "Type A vs. Type B deficiencies", url: canonicalUrl },
  ]),
  buildFaqSchemaFromPairs(FAQ_PAIRS, canonicalUrl),
];

function Prose({ children }: { children: React.ReactNode }) {
  return (
    <div className="text-[16.5px] leading-[1.75] text-ink-2 max-w-[72ch] space-y-5">
      {children}
    </div>
  );
}

function Callout({ children }: { children: React.ReactNode }) {
  return (
    <div className="my-8 border-l-[3px] border-rust pl-5 py-1 text-[15px] leading-[1.65] text-ink-2 max-w-[66ch]">
      {children}
    </div>
  );
}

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

export default function TypeATypeBPage() {
  return (
    <>
      <JsonLd objects={jsonLd} />
      <GovernanceBar />
      <SiteNav stateSlug="california" />

      <main className="min-h-[60vh]" style={{ background: "var(--color-paper)" }}>
        {/* ── Header ── */}
        <div className="border-b border-paper-rule" style={{ background: "var(--color-paper-2)" }}>
          <div className="mx-auto max-w-[860px] px-4 sm:px-6 md:px-10 py-14">
            <nav
              className="flex items-center gap-1.5 mb-6 font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.1em] text-ink-4"
              aria-label="Breadcrumb"
            >
              <Link href="/" className="hover:text-teal transition-colors">Home</Link>
              <span aria-hidden>›</span>
              <Link href="/california/glossary" className="hover:text-teal transition-colors">Glossary</Link>
              <span aria-hidden>›</span>
              <span className="text-ink-3">Deficiency types</span>
            </nav>

            <div className="mb-3 font-[family-name:var(--font-sans)] text-[13px] font-semibold uppercase tracking-[0.14em] text-teal inline-block">
              § Regulatory primer
            </div>
            <h1
              className="font-[family-name:var(--font-display)] font-normal text-[clamp(32px,5vw,56px)] leading-[1.04] tracking-[-0.02em] text-ink mt-3 mb-5"
            >
              Type A vs. Type B citations — <em>which is worse?</em>
            </h1>
            <p className="text-[18px] leading-[1.6] text-ink-3 max-w-[58ch]">
              Every California RCFE inspection report classifies violations as Type A or Type B.
              Here is what that difference means for a family evaluating a memory care facility.
            </p>
            <GuideAnswer
              q="Which is worse, Type A or Type B?"
              a={DIRECT_ANSWER}
              jumps={[
                { href: "#type-a", label: "Type A" },
                { href: "#type-b", label: "Type B" },
                { href: "#faq", label: "FAQ" },
              ]}
              action={{
                href: "/california",
                label: "Read Type A / Type B on a home's record",
              }}
            />
            <div className="mt-6 grid gap-3 sm:grid-cols-2">
              <div className="rounded-[16px] border border-paper-rule bg-paper px-4 py-4">
                <p className="m-0 font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.12em] text-rust">
                  Type A
                </p>
                <p className="mt-2 mb-0 text-[15px] leading-[1.55] text-ink-2">
                  Immediate risk to residents&apos; health, safety, or personal rights. Corrective plan due within 48 hours.
                </p>
              </div>
              <div className="rounded-[16px] border border-paper-rule bg-paper px-4 py-4">
                <p className="m-0 font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.12em] text-teal">
                  Type B
                </p>
                <p className="mt-2 mb-0 text-[15px] leading-[1.55] text-ink-2">
                  Every other California RCFE violation that did not meet the immediate-risk test. Still a cited failure on the public record.
                </p>
              </div>
            </div>
            <div className="mt-8 max-w-[72ch]">
              <AuthorByline lastReviewed={DATE_UPDATED} className="border-b-0 pb-0 mb-0" />
              <GuideFacilityModule />
            </div>
          </div>
        </div>

        {/* ── Body ── */}
        <div className="mx-auto max-w-[860px] px-4 sm:px-6 md:px-10 py-14">

          <H2 id="the-law">The regulatory basis</H2>
          <Prose>
            <p>
              Every deficiency cited during a CDSS Community Care Licensing inspection of a
              Residential Care Facility for the Elderly (RCFE) is classified as either a{" "}
              <strong>Type A</strong> or a <strong>Type B</strong> deficiency under Title 22,
              California Code of Regulations. Inspectors record that classification on CDSS form LIC 809.
            </p>
            <p>
              The classification does not reflect whether the facility corrected the problem —
              only whether inspectors determined the violation created an immediate risk at the
              time of the visit.
            </p>
          </Prose>
          <DataFootnote
            source="Title 22, California Code of Regulations · CDSS form LIC 809 · California CDSS Community Care Licensing"
            refreshed={DATE_PUBLISHED}
          />

          <H2 id="type-a">Type A — immediate risk</H2>
          <Prose>
            <p>
              A <strong>Type A deficiency</strong> is cited when inspectors determine that the
              violation &ldquo;presents an immediate risk to the health, safety, or personal rights of
              the clients in care.&rdquo; In practice, this means inspectors witnessed — or found
              strong evidence of — a condition that could harm residents now, not hypothetically.
            </p>
            <p>Common Type A triggers in memory care inspections include:</p>
            <ul className="list-disc pl-5 space-y-1.5">
              <li>A resident found injured and unattended with no incident report filed</li>
              <li>Medications administered to the wrong resident (§87465)</li>
              <li>
                Failure to maintain a secured perimeter for a memory care unit, resulting in
                a resident elopement or near-elopement (§87706)
              </li>
              <li>
                Physical or verbal abuse by staff witnessed by the inspector (§87468)
              </li>
              <li>
                Immediate health risk from unsanitary conditions — pest infestation,
                contaminated food, or absent hot water
              </li>
            </ul>
          </Prose>

          <Callout>
            After a Type A deficiency is cited, the facility is required to submit a corrective
            action plan within 48 hours and may face civil penalties starting at $150 per day.
            Repeat Type A findings in the same regulatory domain within 12 months can trigger
            license probation.
          </Callout>

          <H2 id="type-b">Type B — lesser violation</H2>
          <Prose>
            <p>
              A <strong>Type B deficiency</strong> covers every other violation that does not
              meet the immediate-risk threshold. Type B findings are still regulatory failures —
              they appear on the permanent public record and must be corrected — but inspectors
              determined that residents were not in immediate danger at the time of the visit.
            </p>
            <p>Common Type B findings in memory care inspections include:</p>
            <ul className="list-disc pl-5 space-y-1.5">
              <li>
                Missing or incomplete staff training records for dementia-specific programming
                (§87705)
              </li>
              <li>
                Resident care plans not updated within the required 30-day window after a
                change in condition
              </li>
              <li>Missing or expired Food Handler certificates</li>
              <li>
                Failure to post required consumer information (resident rights,
                LPA contact information)
              </li>
              <li>Minor documentation gaps in medication logs or incident reports</li>
            </ul>
          </Prose>

          <H2 id="what-to-look-for">What to look for when reading a facility profile</H2>
          <Prose>
            <p>
              When you read an inspection record on a StarlynnCare facility page, look at both
              the <em>type</em> and the <em>pattern</em>:
            </p>
          </Prose>

          <div className="mt-6 grid gap-4 sm:grid-cols-2">
            <div className="border border-paper-rule rounded-lg p-5 bg-paper-2">
              <p className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.12em] text-rust mb-2">
                Higher concern
              </p>
              <ul className="text-[14px] leading-[1.65] text-ink-2 space-y-1.5 list-disc pl-4">
                <li>Any Type A finding in the last 24 months</li>
                <li>More than one Type A in the last 36 months</li>
                <li>Repeat findings in the same regulatory section</li>
                <li>Type B patterns in §87705 or §87706 (dementia-specific regulations)</li>
                <li>Findings tied to a complaint that was substantiated</li>
              </ul>
            </div>
            <div className="border border-paper-rule rounded-lg p-5 bg-paper-2">
              <p className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.12em] text-teal mb-2">
                Lower concern
              </p>
              <ul className="text-[14px] leading-[1.65] text-ink-2 space-y-1.5 list-disc pl-4">
                <li>Single isolated Type B finding, corrected promptly</li>
                <li>Documentation gap (paperwork), not a care gap</li>
                <li>No repeat of the same violation across inspections</li>
                <li>Routine inspection with only food-service or housekeeping findings</li>
                <li>No complaints substantiated in the last 36 months</li>
              </ul>
            </div>
          </div>

          <H2 id="questions-to-ask">Questions to ask on a facility tour</H2>
          <Prose>
            <p>
              If a facility has a Type A or a repeat Type B in its record, these are reasonable
              questions to raise directly with the administrator:
            </p>
          </Prose>
          <ul className="mt-4 space-y-3 text-[15px] leading-[1.65] text-ink-2 list-disc pl-6 max-w-[68ch]">
            <li>
              &ldquo;Your last inspection cited a [Type A / Type B] finding in [area]. Can you walk me
              through what happened and what has changed since then?&rdquo;
            </li>
            <li>
              &ldquo;How does the facility track whether staff dementia-care training is current?&rdquo;
            </li>
            <li>
              &ldquo;What is your protocol when a memory care resident becomes agitated or attempts
              to leave the unit?&rdquo;
            </li>
          </ul>

          <H2 id="on-starlynn">How StarlynnCare uses deficiency data</H2>

          <LibraryOfferCta
            slug="type-a-type-b"
            eyebrow="Free · Red Flags Cheat Sheet"
            headline="10 red flags in inspection reports — the cheat sheet."
            sub="The specific citation patterns that experienced families watch for: repeat violations in the same area, Type A findings from the last 24 months, overnight supervision gaps, and what to say when you bring them up on a tour."
            ctaLabel="Send me the cheat sheet →"
            kind="email"
            magnet="redflags_cheatsheet"
          />
          <Prose>
            <p>
              Each facility profile on StarlynnCare displays the count and type of deficiencies
              from CDSS inspection records ingested directly from the public CCLD transparency
              API. Type A findings are surfaced prominently; repeat findings across the same
              regulatory section are flagged.
            </p>
          </Prose>

          <LibraryCta stateSlug="california" stateName="California" />

          <div id="faq" className="mt-16 border-t border-paper-rule pt-12 space-y-6">
            <p className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.14em] text-rust">
              Frequently asked
            </p>
            <dl className="space-y-6">
              {FAQ_PAIRS.map((f) => (
                <div key={f.q}>
                  <dt className="font-semibold text-ink">{f.q}</dt>
                  <dd className="mt-2 text-[15px] leading-relaxed text-ink-2">{f.a}</dd>
                </div>
              ))}
            </dl>
          </div>

          <div className="mt-10 pt-8 border-t border-paper-rule flex flex-col gap-3 text-[14px] text-ink-3">
            <p>
              <Link href="/california" className="text-teal underline underline-offset-4 hover:text-teal/80">
                Browse California memory care facilities →
              </Link>
            </p>
            <p>
              <Link href="/methodology" className="text-teal underline underline-offset-4 hover:text-teal/80">
                How the comparison is calculated →
              </Link>
            </p>
            <p>
              <Link href="/california/cost-guide" className="text-teal underline underline-offset-4 hover:text-teal/80">
                What memory care costs in California →
              </Link>
            </p>
          </div>
          <DataFootnote
            source="CA CDSS Community Care Licensing · Title 22, California Code of Regulations · CDSS form LIC 809"
            refreshed={DATE_PUBLISHED}
            note="All inspection data sourced from CDSS public CCLD transparency records"
          />
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
