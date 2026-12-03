import type { Metadata } from "next";
import Link from "next/link";
import { JsonLd } from "@/components/seo/JsonLd";
import { canonicalFor } from "@/lib/seo/canonical";
import { buildBreadcrumbList } from "@/lib/seo/schema";
import { MISSING_FILE_LABEL, reviewRecords } from "@/lib/wa-review/loadQueue";

export const metadata: Metadata = {
  title: "Washington report review",
  robots: { index: false, follow: false },
  alternates: { canonical: canonicalFor("/internal/wa-review") },
};

export default function WaReviewListPage() {
  const rows = reviewRecords();
  const crumbs = buildBreadcrumbList([
    { name: "StarlynnCare", url: canonicalFor("/") },
    { name: "Washington report review", url: canonicalFor("/internal/wa-review") },
  ]);

  return (
    <main className="mx-auto max-w-5xl px-4 py-8 sm:px-6">
      <JsonLd objects={[crumbs]} />
      <p
        className="font-[family-name:var(--font-mono)] text-[11px] uppercase tracking-[0.12em]"
        style={{ color: "var(--color-ink-4)" }}
      >
        Internal
      </p>
      <h1 className="mt-2 font-[family-name:var(--font-display)] text-[36px] leading-tight">
        Washington report review
      </h1>
      <p className="mt-3 max-w-2xl text-[15px] leading-relaxed" style={{ color: "var(--color-ink-3)" }}>
        {rows.length} letters. Open one, check the PDF, and approve the cited report or mark skip.
      </p>
      <ul className="mt-8 divide-y" style={{ borderColor: "var(--color-paper-rule)" }}>
        {rows.map(({ queue, prefill }) => (
          <li key={queue.license} className="py-3" style={{ borderColor: "var(--color-paper-rule)" }}>
            <Link
              href={`/internal/wa-review/${queue.license}`}
              className="flex flex-col gap-1 sm:flex-row sm:items-baseline sm:justify-between"
            >
              <span className="font-[family-name:var(--font-mono)] text-[14px]">
                {queue.license}
              </span>
              <span className="text-[14px]" style={{ color: "var(--color-ink-2)" }}>
                {queue.source_missing
                  ? MISSING_FILE_LABEL
                  : `${prefill.letter_kind ?? "unread"} letter · cited ${prefill.cited_report_kind ?? "—"} ${prefill.cited_report_date ?? ""}`}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </main>
  );
}
