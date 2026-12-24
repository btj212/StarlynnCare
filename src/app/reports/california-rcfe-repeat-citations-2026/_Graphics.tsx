import Link from "next/link";
import {
  CHECKED_RECORDS,
  RECORD_YEARS,
  REPORT_COUNTS,
  TOP_RULES,
  sharePct,
  type CheckedRecord,
} from "@/lib/content/reports/california-rcfe-repeat-citations-2026";

/**
 * Five small graphics for the repeat citations report. One color rule holds
 * across all of them: rust marks what the state cited, soft teal is context.
 */

const num = (n: number) => n.toLocaleString("en-US");

const CARD =
  "rounded-[22px] border border-clearing-rule-2 bg-clearing-card shadow-[var(--shadow-card)]";

function House({ cited }: { cited: boolean }) {
  return (
    <svg viewBox="0 0 48 48" aria-hidden="true" className="h-auto w-full">
      <path
        d="M24 5 L44 21 V41 a2 2 0 0 1 -2 2 H30 V31 a6 6 0 0 0 -12 0 V43 H6 a2 2 0 0 1 -2 -2 V21 Z"
        className={cited ? "fill-rust" : "fill-teal-soft"}
      />
    </svg>
  );
}

/** Eight houses, one filled. */
export function OneInEight() {
  return (
    <figure className={`m-0 p-7 sm:p-9 ${CARD}`}>
      <div
        role="img"
        aria-label="Eight houses. One is marked as cited twice within 12 months under the same rule."
        className="grid grid-cols-4 gap-x-4 gap-y-5 sm:gap-x-6 sm:gap-y-7"
      >
        {Array.from({ length: 8 }, (_, i) => (
          <House key={i} cited={i === 5} />
        ))}
      </div>
      <figcaption className="mt-7 border-t border-clearing-rule-2 pt-5 text-[15px] leading-[1.5] text-ink-3">
        <span className="font-semibold text-ink">
          {num(REPORT_COUNTS.citedTwice)} of {num(REPORT_COUNTS.homes)} homes
        </span>{" "}
        were cited twice within 12 months under the same state rule.
      </figcaption>
    </figure>
  );
}

function ShareBar({ label, part, whole }: { label: string; part: number; whole: number }) {
  const pct = sharePct(part, whole);
  return (
    <div>
      <div className="flex items-baseline justify-between gap-4">
        <span className="text-[15px] text-ink-2">{label}</span>
        <span className="text-[30px] font-semibold leading-none tracking-[-0.02em] text-ink">
          {pct}%
        </span>
      </div>
      <div className="mt-3 h-3.5 rounded-r-[4px] bg-teal-soft">
        <div className="h-full rounded-r-[4px] bg-rust" style={{ width: `${pct}%` }} />
      </div>
      <p className="mt-2 text-[13px] text-ink-3">
        {num(part)} of {num(whole)} homes
      </p>
    </div>
  );
}

/** Share of homes cited twice, by licensed size. */
export function ShareBySize() {
  return (
    <figure className={`m-0 flex flex-col p-7 sm:p-8 ${CARD}`}>
      <h3 className="m-0 text-[17px] font-semibold leading-[1.35] text-ink">
        Homes cited twice under the same rule
      </h3>
      <div className="mt-7 space-y-8">
        <ShareBar
          label="50 or more beds"
          part={REPORT_COUNTS.largeCitedTwice}
          whole={REPORT_COUNTS.largeHomes}
        />
        <ShareBar
          label="Under 50 beds"
          part={REPORT_COUNTS.smallerCitedTwice}
          whole={REPORT_COUNTS.smallerHomes}
        />
      </div>
    </figure>
  );
}

function VisitDots({ label, count }: { label: string; count: number }) {
  return (
    <div>
      <div className="flex items-baseline justify-between gap-4">
        <span className="text-[15px] text-ink-2">{label}</span>
        <span className="text-[30px] font-semibold leading-none tracking-[-0.02em] text-ink">
          {count}
        </span>
      </div>
      <div
        role="img"
        aria-label={`${count} inspection dates`}
        className="mt-3 flex flex-wrap gap-1.5"
      >
        {Array.from({ length: count }, (_, i) => (
          <span key={i} className="h-3.5 w-3.5 rounded-full bg-teal" />
        ))}
      </div>
    </div>
  );
}

/** The caveat that belongs beside the size comparison. */
export function VisitsBySize() {
  return (
    <figure className={`m-0 flex flex-col p-7 sm:p-8 ${CARD}`}>
      <h3 className="m-0 text-[17px] font-semibold leading-[1.35] text-ink">
        Inspection dates at the typical home
      </h3>
      <div className="mt-7 space-y-8">
        <VisitDots label="50 or more beds" count={REPORT_COUNTS.medianVisitsLarge} />
        <VisitDots label="6 beds or fewer" count={REPORT_COUNTS.medianVisitsSmall} />
      </div>
      <figcaption className="mt-auto pt-7 text-[13px] leading-[1.5] text-ink-3">
        Median since January 2022. More visits mean more chances to be cited.
      </figcaption>
    </figure>
  );
}

/** Five rules most often cited twice. */
export function RuleBars() {
  const max = TOP_RULES[0].homes;
  return (
    <ol className="m-0 list-none space-y-6 p-0">
      {TOP_RULES.map((row) => (
        <li key={row.rule}>
          <div className="flex items-baseline justify-between gap-4">
            <span className="text-[17px] leading-[1.35] text-ink">{row.plain}</span>
            <span className="text-[17px] font-semibold tabular-nums text-ink">{row.homes}</span>
          </div>
          <div className="mt-2 h-2.5">
            <div
              className="h-full rounded-r-[4px] bg-rust"
              style={{ width: `${(row.homes / max) * 100}%` }}
            />
          </div>
          <p className="mt-1.5 font-[family-name:var(--font-mono)] text-[12px] text-ink-3">
            Rule {row.rule}
          </p>
        </li>
      ))}
    </ol>
  );
}

const longDate = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-US", {
    month: "long",
    day: "numeric",
    year: "numeric",
    timeZone: "UTC",
  });

function RecordCard({ record }: { record: CheckedRecord }) {
  return (
    <li className={`p-6 sm:p-8 ${CARD}`}>
      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.15fr)] lg:gap-12">
        <div>
          <h3 className="m-0 font-[family-name:var(--font-display)] text-[27px] font-normal leading-[1.12] text-ink">
            <Link
              href={record.href}
              className="text-ink underline decoration-teal/30 decoration-1 underline-offset-[5px] transition-colors hover:text-teal hover:decoration-teal"
            >
              {record.name}
            </Link>
          </h3>
          <p className="mt-2 text-[14px] text-ink-3">
            {record.city} · {record.beds} beds
          </p>
          <p className="mt-4 text-[15px] leading-[1.55] text-ink-2">{record.note}</p>
        </div>

        <div>
          <p className="m-0 text-[15px] leading-[1.45] text-ink-2">
            <span className="text-[30px] font-semibold leading-none tracking-[-0.02em] text-ink">
              {record.dates.length}
            </span>{" "}
            dates cited: {record.plain.toLowerCase()}
          </p>
          <div
            role="img"
            aria-label={RECORD_YEARS.map(
              (y) => `${y}: ${record.dates.filter((d) => d.startsWith(String(y))).length}`,
            ).join(", ")}
            className="mt-5 grid grid-cols-5 border-t border-clearing-rule-2"
          >
            {RECORD_YEARS.map((year, i) => {
              const dates = record.dates.filter((d) => d.startsWith(String(year)));
              return (
                <div
                  key={year}
                  className={`px-2 pt-3 first:pl-0 sm:px-3 ${i > 0 ? "border-l border-clearing-rule-2" : ""}`}
                >
                  <div className="text-[12px] tabular-nums text-ink-3">{year}</div>
                  <div className="mt-3 flex min-h-[40px] flex-wrap content-start gap-1.5">
                    {dates.map((d) => (
                      <span
                        key={d}
                        title={longDate(d)}
                        className="h-3 w-3 rounded-full bg-rust sm:h-3.5 sm:w-3.5"
                      />
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
          <details className="mt-4 text-[14px] text-ink-3">
            <summary className="cursor-pointer py-1 text-teal">
              Every date under rule {record.rule}
            </summary>
            <p className="mt-2 leading-[1.7]">{record.dates.map(longDate).join(" · ")}</p>
          </details>
        </div>
      </div>
    </li>
  );
}

/** Four homes, one dot for each date the state cited the rule. */
export function CheckedRecords() {
  return (
    <ul className="m-0 list-none space-y-5 p-0">
      {CHECKED_RECORDS.map((record) => (
        <RecordCard key={record.name} record={record} />
      ))}
    </ul>
  );
}
