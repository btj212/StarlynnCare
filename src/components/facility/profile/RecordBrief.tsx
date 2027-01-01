import { CITATION_TEXT_LABEL } from "@/lib/facility/citationTextKind";
import { contractReviewHref, contractReviewTerms } from "@/lib/facility/contractReview";
import { citationWords } from "@/lib/states/online";
import type { BriefFinding, RecordBrief as RecordBriefData } from "@/lib/facility/recordBrief";
import {
  BriefFindingLink,
  ReviewOfferLink,
  ReviewOfferSeen,
} from "@/components/facility/profile/RecordBriefClient";

const LABEL = "font-[family-name:var(--font-sans)] text-[13px] font-semibold text-teal";
const LINK = "font-semibold text-teal underline underline-offset-4";

function Ask({ children }: { children: string }) {
  return (
    <p className="mt-3 border-l-2 border-teal pl-3 text-[15px] leading-relaxed text-ink">
      {children}
    </p>
  );
}

function levelClass(rank: number): string {
  if (rank >= 3) return "bg-rust text-white";
  if (rank === 2) return "bg-gold-soft text-[#6E5520]";
  return "bg-paper-rule text-ink-2";
}

function Finding({ finding }: { finding: BriefFinding }) {
  const { level, report, agencyShort, lookupUrl } = finding;
  return (
    <li className="border-t border-clearing-rule-2 py-6 first:border-t-0 first:pt-0 last:pb-0">
      <p className="text-[14px] leading-snug text-ink-3">
        {finding.date}
        {finding.visitKind ? `, ${finding.visitKind}` : null}
      </p>
      {finding.heading ? (
        <h3 className="mt-1 font-[family-name:var(--font-display)] text-[23px] leading-[1.2] text-ink">
          {finding.heading}
        </h3>
      ) : null}
      {level || finding.fine || finding.repeatVisits > 1 ? (
        <p className="mt-2 flex flex-wrap items-center gap-x-2 gap-y-1.5 text-[13px]">
          {level ? (
            <span className={`rounded-full px-2.5 py-1 leading-none ${levelClass(level.rank)}`}>
              {level.label}
              {level.meaning ? `: ${level.meaning}` : null}
            </span>
          ) : null}
          {finding.fine ? (
            <span className="rounded-full border border-clearing-rule-2 px-2.5 py-1 leading-none text-ink-2">
              Fine: ${finding.fine.toLocaleString("en-US")}
            </span>
          ) : null}
          {finding.repeatVisits > 1 ? (
            <span className="rounded-full border border-clearing-rule-2 px-2.5 py-1 leading-none text-ink-2">
              Same rule cited on {finding.repeatVisits} visits
            </span>
          ) : null}
        </p>
      ) : null}
      {finding.text ? (
        <p className="mt-3 text-[16px] leading-relaxed text-ink-2">
          {finding.textKind === "inspector" ? <>&ldquo;{finding.text}&rdquo;</> : null}
          {finding.textKind === "rule" ? <>The rule: {finding.text}</> : null}
          {finding.textKind === "summary" ? finding.text : null}
        </p>
      ) : (
        <p className="mt-3 text-[16px] leading-relaxed text-ink-2">
          The file we hold has no description of this finding.
        </p>
      )}
      <p className="mt-2 text-[13px] leading-relaxed text-ink-3">
        {finding.text ? CITATION_TEXT_LABEL[finding.textKind] : null}
        {finding.text && finding.rule ? ", " : null}
        {finding.rule}
      </p>
      {finding.ask ? <Ask>{finding.ask}</Ask> : null}
      <p className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-[14px]">
        <BriefFindingLink href={`#inspection-${finding.visitId}`} target="visit" className={LINK}>
          Full visit below
        </BriefFindingLink>
        {report ? (
          <BriefFindingLink href={report.href} target="state_report" className={LINK}>
            {report.opensReport ? `${agencyShort} report` : `${agencyShort} page, find ${finding.date}`}
          </BriefFindingLink>
        ) : lookupUrl ? (
          <BriefFindingLink href={lookupUrl} target="state_report" className={LINK}>
            Look up this home at {agencyShort}
          </BriefFindingLink>
        ) : null}
      </p>
    </li>
  );
}

/** What to read first, what the record leaves out, and what to do before signing. */
export function RecordBrief({
  brief,
  facilityId,
  facilityName,
  stateCode,
}: {
  brief: RecordBriefData;
  stateCode?: string;
  facilityId: string;
  facilityName: string;
}) {
  const { facts, findings, gaps } = brief;
  return (
    <section
      aria-labelledby="record-brief"
      className="mb-16 rounded-[22px] border border-clearing-rule-2 bg-clearing-card shadow-[var(--shadow-card)]"
    >
      <div className="border-b border-clearing-rule-2 px-5 py-6 md:px-9 md:py-8">
        <h2
          id="record-brief"
          className="m-0 font-[family-name:var(--font-display)] text-[clamp(26px,3.2vw,36px)] font-normal leading-[1.12] tracking-[-0.01em] text-ink"
        >
          What to check before you decide
        </h2>
        {facts.length > 0 ? (
          <dl className="mt-5 grid gap-x-10 gap-y-4 sm:grid-cols-2 lg:grid-cols-3">
            {facts.map((fact) => (
              <div key={fact.label}>
                <dt className="text-[13px] text-ink-3">{fact.label}</dt>
                <dd className="m-0 mt-0.5 text-[16px] leading-snug text-ink">{fact.value}</dd>
              </div>
            ))}
          </dl>
        ) : null}
      </div>

      <div className={findings.length > 0 ? "grid lg:grid-cols-[1.45fr_1fr]" : ""}>
        {findings.length > 0 ? (
          <div className="px-5 py-7 md:px-9 md:py-8">
            <p className={LABEL}>
              {citationWords(stateCode, findings.length === 1 ? "The finding to read first" : "Findings to read first")}
            </p>
            <ol className="m-0 mt-5 list-none p-0">
              {findings.map((finding) => (
                <Finding key={finding.id} finding={finding} />
              ))}
            </ol>
            {brief.also.length > 0 ? (
              <div className="mt-6 border-t border-clearing-rule-2 pt-5">
                <p className="text-[15px] text-ink">Also cited</p>
                <ul className="m-0 mt-2 list-none space-y-1.5 p-0 text-[15px] leading-snug">
                  {brief.also.map((item) => (
                    <li key={item.heading}>
                      <BriefFindingLink href={`#inspection-${item.visitId}`} target="visit" className={LINK}>
                        {item.heading}
                      </BriefFindingLink>
                      <span className="text-ink-3">, {item.date}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}
            {brief.findingsRule ? (
              <p className="mt-6 border-t border-clearing-rule-2 pt-4 text-[13px] leading-relaxed text-ink-3">
                {brief.otherFindings > 0
                  ? citationWords(stateCode, `${brief.otherFindings} more ${brief.otherFindings === 1 ? "finding is" : "findings are"} below. `)
                  : null}
                {citationWords(stateCode, brief.findingsRule)}
              </p>
            ) : null}
          </div>
        ) : null}

        <div
          className={
            findings.length > 0
              ? "border-t border-clearing-rule-2 px-5 py-7 md:px-9 md:py-8 lg:border-l lg:border-t-0"
              : "grid gap-10 px-5 py-7 md:px-9 md:py-8 lg:grid-cols-2"
          }
        >
          {gaps.length > 0 ? (
            <div className={findings.length > 0 ? "mb-9" : undefined}>
              <p className={LABEL}>What this record leaves out</p>
              <ul className="m-0 mt-5 list-none space-y-6 p-0">
                {gaps.map((gap) => (
                  <li key={gap.text}>
                    <p className="text-[16px] leading-relaxed text-ink-2">{gap.text}</p>
                    {gap.links?.map((link) => (
                      <p key={link.href} className="mt-2 text-[14px]">
                        <BriefFindingLink href={link.href} target="state_report" className={LINK}>
                          {link.label}
                        </BriefFindingLink>
                      </p>
                    ))}
                    {gap.ask ? <Ask>{gap.ask}</Ask> : null}
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          <ReviewOfferSeen className="rounded-[18px] bg-clearing-chip px-5 py-6 md:px-6">
            <h3 className="m-0 font-[family-name:var(--font-display)] text-[24px] leading-[1.18] text-ink">
              Contract and record review
            </h3>
            <p className="mt-2 text-[15px] leading-relaxed text-ink-2">
              Send the home&rsquo;s agreement before you sign it. A person reads it beside this record and
              emails you within 2 business days:
            </p>
            <ul className="m-0 mt-3 list-disc space-y-1.5 pl-5 text-[15px] leading-snug text-ink-2">
              <li>every fee, and what can raise it</li>
              <li>when the home can ask a resident to leave</li>
              <li>which state findings to settle in writing first</li>
            </ul>
            <ReviewOfferLink
              href={contractReviewHref(facilityId)}
              target="request"
              home={{ id: facilityId, name: facilityName }}
              className="mt-5 inline-flex min-h-12 items-center justify-center rounded-full bg-teal px-6 text-[15px] font-semibold text-white hover:bg-teal-deep"
            >
              Request a review
            </ReviewOfferLink>
            <p className="mt-3 text-[13px] leading-relaxed text-ink-3">
              {contractReviewTerms()}{" "}
              <ReviewOfferLink
                href={`${contractReviewHref(facilityId)}#sample`}
                target="sample"
                home={{ id: facilityId, name: facilityName }}
                className={LINK}
              >
                See a sample
              </ReviewOfferLink>
            </p>
          </ReviewOfferSeen>
        </div>
      </div>
    </section>
  );
}
