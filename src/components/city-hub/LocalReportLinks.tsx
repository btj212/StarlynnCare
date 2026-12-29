import Link from "next/link";
import { localReportPath } from "@/lib/content/reports/local";
import type { LocalReport } from "@/lib/content/reports/local/types";

/** Links a city or county page to the local inspection reports that cover its homes. */
export function LocalReportLinks({ reports }: { reports: LocalReport[] }) {
  if (reports.length === 0) return null;

  return (
    <div id="local-reports" className="mt-10 border-t border-clearing-rule-2 pt-6">
      <p className="m-0 font-[family-name:var(--font-sans)] text-[13px] font-semibold uppercase tracking-[0.14em] text-teal">
        {reports.length === 1 ? "Local report" : "Local reports"}
      </p>
      <ul className="m-0 mt-3 grid list-none gap-4 p-0">
        {reports.map((report) => (
          <li key={report.slug}>
            <Link
              href={localReportPath(report)}
              className="text-[17px] font-semibold text-teal underline underline-offset-4"
            >
              {report.headline}
            </Link>
            <p className="m-0 mt-1 text-[14px] leading-relaxed text-ink-3">
              {report.homesTitle}, from state records read {report.checkedLabel}.
            </p>
          </li>
        ))}
      </ul>
    </div>
  );
}
