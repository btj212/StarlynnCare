import type { OrRegulatoryAction, OrViolation } from "@/lib/types";
import {
  OR_ACTIONS_HEADING,
  OR_LATER_REPORTS_NOTE,
  OR_PORTAL_END_DATE_LABEL,
  OR_REPORT_TEXT_NOT_LOADED,
  OR_VIOLATIONS_HEADING,
  formatOregonLoadedDate,
  newestOregonLoadedAt,
  oregonViolationsLoadedDate,
  orHomeWithholdsCitationClaims,
  orReportCountLabel,
} from "@/lib/facility/orHold";

function loadedDateSentence(dates: Array<string | null | undefined>): string | null {
  const newest = newestOregonLoadedAt(dates);
  if (!newest) return null;
  return oregonViolationsLoadedDate(formatOregonLoadedDate(newest));
}

function shownResult(value: string | null | undefined, hideCodes: boolean): string | null {
  const text = present(value);
  if (!text) return null;
  if (hideCodes && /^cited\b/i.test(text)) return null;
  return text;
}

function present(value: string | null | undefined): string | null {
  const text = value?.trim();
  return text ? text : null;
}

function levelLabel(level: number | null, levelText: string | null): string | null {
  const text = present(levelText);
  if (text) return text;
  if (level == null) return null;
  return `Level ${level}`;
}

function FullText({ label, text }: { label: string; text: string }) {
  const long = text.length > 600;
  const body = (
    <p className="m-0 whitespace-pre-wrap font-[family-name:var(--font-sans)] text-[15px] leading-relaxed text-ink-2">
      {text}
    </p>
  );
  if (!long) {
    return (
      <div className="mt-3">
        <div className="mb-1 font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.08em] text-ink-3">
          {label}
        </div>
        {body}
      </div>
    );
  }
  return (
    <details className="mt-3">
      <summary className="cursor-pointer font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.08em] text-ink-3">
        {label} — show more
      </summary>
      {body}
    </details>
  );
}

function Fact({ label, value }: { label: string; value: string | null }) {
  if (!value) return null;
  return (
    <p className="m-0 mt-2 font-[family-name:var(--font-sans)] text-[15px] leading-snug text-ink-2">
      <span className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.08em] text-ink-3">
        {label}{" "}
      </span>
      {value}
    </p>
  );
}

/**
 * Oregon violation reports, dated on their own. Never nested under a visit.
 * Zero rows print nothing: an empty table can mean the records are not loaded.
 */
export function OrViolationsList({
  rows,
  unavailable = false,
}: {
  rows: OrViolation[];
  unavailable?: boolean;
}) {
  if (unavailable || rows.length === 0) return null;
  const label = loadedDateSentence(rows.map((row) => row.loaded_at));
  const hideCodes = orHomeWithholdsCitationClaims({ state: "OR" });
  return (
    <section className="mt-10 border-t border-paper-rule pt-8" aria-labelledby="or-violations-heading">
      <h2
        id="or-violations-heading"
        className="m-0 font-[family-name:var(--font-display)] text-[clamp(28px,4vw,40px)] font-normal leading-[1.05] text-ink"
      >
        {OR_VIOLATIONS_HEADING}
      </h2>
      {label ? (
        <p className="mt-3 mb-0 font-[family-name:var(--font-sans)] text-[15px] leading-relaxed text-ink-2">
          {label}
        </p>
      ) : null}
      <p className="mt-2 mb-0 font-[family-name:var(--font-mono)] text-[12px] tracking-[0.04em] text-ink-3">
        {orReportCountLabel(rows.length, "violation report")}
      </p>
      <p className="mt-1 mb-0 font-[family-name:var(--font-sans)] text-[15px] leading-relaxed text-ink-2">
        {OR_LATER_REPORTS_NOTE}
      </p>
      <ul className="m-0 mt-6 list-none p-0">
        {rows.map((row, index) => {
          const allegation = present(row.allegation);
          const findings = present(row.findings);
          return (
            <li key={`${row.report_number ?? "report"}-${index}`} className="border-b border-paper-rule py-5">
              <div className="font-[family-name:var(--font-mono)] text-[12px] tracking-[0.04em] text-ink-2">
                {[row.violation_date, row.report_number].filter(Boolean).join(" · ")}
              </div>
              <div className="mt-1 font-[family-name:var(--font-display)] text-[20px] text-ink">
                {[row.violation_type, levelLabel(row.level, row.level_text)].filter(Boolean).join(" · ")}
              </div>
              {allegation ? <Fact label="Allegation" value={allegation} /> : null}
              <Fact label="Result" value={shownResult(row.result, hideCodes)} />
              {hideCodes ? null : (
                <Fact label="Rules" value={present(row.rules_violated) ?? present(row.rule_codes)} />
              )}
              {findings ? (
                <FullText label="Findings" text={findings} />
              ) : (
                <p className="m-0 mt-3 font-[family-name:var(--font-sans)] text-[15px] leading-relaxed text-ink-2">
                  {OR_REPORT_TEXT_NOT_LOADED}
                </p>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}

/**
 * Oregon regulatory actions, dated on their own. A missing end date is omitted.
 */
export function OrRegulatoryActionsList({
  rows,
  unavailable = false,
}: {
  rows: OrRegulatoryAction[];
  unavailable?: boolean;
}) {
  if (unavailable || rows.length === 0) return null;
  const label = loadedDateSentence(rows.map((row) => row.loaded_at));
  const hideCodes = orHomeWithholdsCitationClaims({ state: "OR" });
  return (
    <section className="mt-10 border-t border-paper-rule pt-8" aria-labelledby="or-actions-heading">
      <h2
        id="or-actions-heading"
        className="m-0 font-[family-name:var(--font-display)] text-[clamp(28px,4vw,40px)] font-normal leading-[1.05] text-ink"
      >
        {OR_ACTIONS_HEADING}
      </h2>
      {label ? (
        <p className="mt-3 mb-0 font-[family-name:var(--font-sans)] text-[15px] leading-relaxed text-ink-2">
          {label}
        </p>
      ) : null}
      <p className="mt-2 mb-0 font-[family-name:var(--font-mono)] text-[12px] tracking-[0.04em] text-ink-3">
        {orReportCountLabel(rows.length, "regulatory action")}
      </p>
      <p className="mt-1 mb-0 font-[family-name:var(--font-sans)] text-[15px] leading-relaxed text-ink-2">
        {OR_LATER_REPORTS_NOTE}
      </p>
      <ul className="m-0 mt-6 list-none p-0">
        {rows.map((row, index) => {
          const allegation = present(row.allegation);
          const description = present(row.description);
          const findings = present(row.findings);
          return (
            <li
              key={`${row.reference_number ?? row.sanction_number ?? "action"}-${index}`}
              className="border-b border-paper-rule py-5"
            >
              <div className="font-[family-name:var(--font-mono)] text-[12px] tracking-[0.04em] text-ink-2">
                {[row.effective_date, row.reference_number ?? row.sanction_number].filter(Boolean).join(" · ")}
              </div>
              {row.action_type ? (
                <div className="mt-1 font-[family-name:var(--font-display)] text-[20px] text-ink">
                  {row.action_type}
                </div>
              ) : null}
              {allegation ? <Fact label="Allegation" value={allegation} /> : null}
              <Fact label={OR_PORTAL_END_DATE_LABEL} value={present(row.end_date)} />
              {hideCodes ? null : <Fact label="Rules" value={present(row.rules_violated)} />}
              {description ? <FullText label="Description" text={description} /> : null}
              {findings ? (
                <FullText label="Findings" text={findings} />
              ) : (
                <p className="m-0 mt-3 font-[family-name:var(--font-sans)] text-[15px] leading-relaxed text-ink-2">
                  {OR_REPORT_TEXT_NOT_LOADED}
                </p>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
