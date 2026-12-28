import Link from "next/link";
import { LOCAL_REPORTS, localReportPath } from "@/lib/content/reports/local";

const BY_AREA = [...LOCAL_REPORTS].sort((a, b) => a.area.localeCompare(b.area));

/** Every local inspection report, A to Z by area. */
export function LocalReportList() {
  return (
    <ul className="m-0 grid list-none gap-x-12 p-0 md:grid-cols-2">
      {BY_AREA.map((report) => (
        <li key={report.slug} className="border-t border-clearing-rule-2">
          <Link href={localReportPath(report)} className="group block py-5 no-underline">
            <span className="block font-[family-name:var(--font-display)] text-[22px] leading-snug text-ink group-hover:text-teal">
              {report.area}
            </span>
            <span className="mt-1 block text-[14.5px] leading-relaxed text-ink-2">{report.headline}</span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
