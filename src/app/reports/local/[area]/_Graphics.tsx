import Link from "next/link";
import type { LocalFinding, LocalHome, PairedHome } from "@/lib/content/reports/local/types";

/** One color rule across every graphic: rust is a state citation, teal is context. */

const CARD =
  "rounded-[22px] border border-clearing-rule-2 bg-clearing-card shadow-[var(--shadow-card)]";

const day = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-US", {
    month: "long",
    day: "numeric",
    year: "numeric",
    timeZone: "UTC",
  });

const month = (iso: string) =>
  new Date(`${iso}T00:00:00Z`).toLocaleDateString("en-US", {
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });

export function HomeName({ home }: { home: LocalHome }) {
  if (!home.href) return <>{home.name}</>;
  return (
    <Link
      href={home.href}
      className="text-inherit underline decoration-teal/30 decoration-1 underline-offset-[5px] transition-colors hover:text-teal hover:decoration-teal"
    >
      {home.name}
    </Link>
  );
}

const ORDINALS = ["", "", "second ", "third ", "fourth ", "fifth ", "sixth ", "seventh ", "eighth ", "ninth ", "tenth "];

/**
 * Where a home stands on citations among every home in the chart, in words.
 * Counts from whichever end is nearer, and says when homes share a count.
 */
export function rankInWords(home: LocalHome, homes: LocalHome[]): string {
  const more = homes.filter((h) => h.citations > home.citations).length;
  const fewer = homes.filter((h) => h.citations < home.citations).length;
  const tied = homes.filter((h) => h.citations === home.citations).length > 1;
  const word = more <= fewer ? `${ORDINALS[more + 1]}most` : fewer === 0 ? "fewest" : `${ORDINALS[fewer + 1]}fewest`;
  return `${word} of ${homes.length} homes${tied ? ", tied" : ""}`;
}

const capitalize = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

/** One of the two homes compared: a dot for each citation, then the facts that make them comparable. */
export function PairCard({ home, homes }: { home: PairedHome; homes: LocalHome[] }) {
  const cited = home.citations > 0;
  const facts: [string, string][] = [
    ["Licensed beds", String(home.beds)],
    [`Residents, ${month(home.residentsOn)}`, String(home.residents)],
    [`State visits since ${month(home.firstVisit)}`, String(home.visits)],
    ["Complaints investigated", String(home.complaints)],
  ];
  return (
    <article className={`flex flex-col p-7 sm:p-9 ${CARD}`}>
      <h2 className="m-0 text-[18px] font-semibold leading-[1.3] text-ink">
        <HomeName home={home} />
      </h2>
      <p className="mt-5 flex items-baseline gap-3">
        <span
          className={`text-[84px] font-semibold leading-[0.85] tracking-[-0.045em] ${cited ? "text-rust" : "text-teal"}`}
        >
          {home.citations}
        </span>
        <span className="text-[16px] text-ink-2">state {home.citations === 1 ? "citation" : "citations"}</span>
      </p>
      <p className="m-0 mt-4 text-[15px] font-semibold text-ink-2">{capitalize(rankInWords(home, homes))}</p>
      {cited ? (
        <div aria-hidden="true" className="mt-6 flex flex-wrap content-start gap-[7px] md:min-h-[78px]">
          {Array.from({ length: home.citations }, (_, i) => (
            <span key={i} className="h-3.5 w-3.5 rounded-full bg-rust" />
          ))}
        </div>
      ) : (
        <p className="m-0 mt-6 font-[family-name:var(--font-display)] text-[26px] leading-[1.25] text-teal md:min-h-[78px]">
          {home.visits} state visits ended without a citation.
        </p>
      )}
      <dl className="m-0 mt-7">
        {facts.map(([label, value]) => (
          <div key={label} className="flex justify-between gap-4 border-t border-clearing-rule-2 py-3 text-[15px]">
            <dt className="text-ink-3">{label}</dt>
            <dd className="m-0 font-semibold tabular-nums text-ink">{value}</dd>
          </div>
        ))}
      </dl>
      {home.licenseNote ? (
        <p className="m-0 mt-5 rounded-xl bg-rust-soft px-4 py-3 text-[15px] leading-[1.5] text-ink">{home.licenseNote}</p>
      ) : null}
    </article>
  );
}

function Quote({ children }: { children: string }) {
  return (
    <blockquote className="m-0 mt-4 font-[family-name:var(--font-display)] text-[21px] leading-[1.3] text-ink">
      “{children}”
    </blockquote>
  );
}

type Result = LocalFinding & { result: string };

export function SameComplaint({ cited, clear }: { cited: Result; clear: Result }) {
  return (
    <div className="mt-10 grid gap-5 md:mt-12 md:grid-cols-2 md:gap-6">
      {[cited, clear].map((item, i) => (
        <article key={item.title} className={`p-7 sm:p-9 ${CARD}`}>
          <p
            className={`m-0 inline-block rounded-full px-3.5 py-1.5 text-[13px] font-semibold ${
              i === 0 ? "bg-rust text-white" : "bg-teal-soft text-teal-deep"
            }`}
          >
            {item.result}
          </p>
          <h3 className="m-0 mt-5 text-[18px] font-semibold leading-[1.3] text-ink">{item.title}</h3>
          <p className="mt-1 text-[14px] text-ink-3">{day(item.date)}</p>
          {item.quote ? <Quote>{item.quote}</Quote> : null}
          <p className="mt-4 text-[15.5px] leading-[1.6] text-ink-2">{item.text}</p>
        </article>
      ))}
    </div>
  );
}

/** Findings in date order, each with the report date and the state's own words. */
export function Findings({ findings, tone }: { findings: LocalFinding[]; tone: "cited" | "clear" }) {
  return (
    <ol className="m-0 list-none p-0">
      {findings.map((f, i) => (
        <li key={`${f.date}-${f.title}`} className="grid grid-cols-[14px_minmax(0,1fr)] gap-x-5">
          <div className="flex flex-col items-center" aria-hidden="true">
            <span className={`mt-1.5 h-3.5 w-3.5 rounded-full ${tone === "cited" ? "bg-rust" : "bg-teal"}`} />
            {i < findings.length - 1 ? <span className="w-px flex-1 bg-clearing-rule-2" /> : null}
          </div>
          <div className={i < findings.length - 1 ? "pb-10" : ""}>
            <p className="m-0 text-[14px] text-ink-3">{day(f.date)}</p>
            <h3 className="m-0 mt-1 text-[18px] font-semibold leading-[1.35] text-ink">{f.title}</h3>
            {f.quote ? <Quote>{f.quote}</Quote> : null}
            <p className="mt-3 text-[15.5px] leading-[1.6] text-ink-2">{f.text}</p>
          </div>
        </li>
      ))}
    </ol>
  );
}

/** Every state visit to the home with few or no citations, one dot each, grouped by why the state came. */
export function VisitDots({ groups }: { groups: { count: number; label: string }[] }) {
  const tones = ["bg-teal", "bg-teal-soft", "border-2 border-teal-soft bg-transparent"];
  return (
    <div className={`p-7 sm:p-8 ${CARD}`}>
      <div aria-hidden="true" className="flex flex-wrap gap-2.5">
        {groups.flatMap(({ count }, g) =>
          Array.from({ length: count }, (_, i) => (
            <span key={`${g}-${i}`} className={`h-6 w-6 rounded-full ${tones[g]}`} />
          )),
        )}
      </div>
      <ul className="m-0 mt-7 flex list-none flex-wrap gap-x-8 gap-y-2 border-t border-clearing-rule-2 p-0 pt-5 text-[15px] text-ink-2">
        {groups.map(({ count, label }, g) => (
          <li key={label} className="flex items-center gap-2.5">
            <span aria-hidden="true" className={`h-3.5 w-3.5 shrink-0 rounded-full ${tones[g]}`} />
            {count} {label}
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Every home in the size group, most citations first, with its rank. Homes with the same count share a rank. */
export function CitationBars({ homes }: { homes: LocalHome[] }) {
  const max = Math.max(...homes.map((h) => h.citations));
  return (
    <ol className="m-0 mt-10 list-none p-0 md:mt-12">
      {homes.map((home) => (
        <li
          key={home.license}
          className="grid items-center gap-x-8 gap-y-3 border-t border-clearing-rule-2 py-4 md:grid-cols-[minmax(0,0.42fr)_minmax(0,0.58fr)]"
        >
          <div className="grid grid-cols-[2ch_minmax(0,1fr)] gap-x-4">
            <span className="text-[16.5px] font-semibold leading-[1.35] tabular-nums text-ink-3">
              {homes.filter((h) => h.citations > home.citations).length + 1}
            </span>
            <div>
              <p className="m-0 text-[16.5px] leading-[1.35] text-ink">
                <HomeName home={home} />
              </p>
              <p className="m-0 mt-0.5 text-[13.5px] text-ink-3">
                {home.beds} beds · {home.visits} visits
              </p>
            </div>
          </div>
          <div className="flex items-center gap-4">
            {home.citations > 0 ? (
              <span
                aria-hidden="true"
                className="h-3.5 rounded-r-[4px] bg-rust"
                style={{ width: `${(home.citations / max) * 88}%` }}
              />
            ) : null}
            <span
              className={`text-[17px] font-semibold tabular-nums ${home.citations > 0 ? "text-ink" : "text-teal"}`}
            >
              {home.citations}
            </span>
          </div>
        </li>
      ))}
    </ol>
  );
}
