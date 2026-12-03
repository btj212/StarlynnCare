import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { JsonLd } from "@/components/seo/JsonLd";
import { PrefillBox } from "@/components/wa-review/PrefillBox";
import { ReviewForm } from "@/components/wa-review/ReviewForm";
import { canonicalFor } from "@/lib/seo/canonical";
import { buildBreadcrumbList } from "@/lib/seo/schema";
import { formStart } from "@/lib/wa-review/decide";
import { MISSING_FILE_LABEL, reviewRecord } from "@/lib/wa-review/loadQueue";
import { readStatus } from "@/lib/wa-review/store";
import { draftSummary } from "@/lib/wa-review/summaryDraft";
import { ASIS_COUNT_NOTE, ASIS_LICENSE } from "@/lib/wa-review/types";

type Props = { params: Promise<{ license: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { license } = await params;
  return {
    title: `Review ${license}`,
    robots: { index: false, follow: false },
    alternates: { canonical: canonicalFor(`/internal/wa-review/${license}`) },
  };
}

export default async function WaReviewDetailPage({ params }: Props) {
  const { license } = await params;
  const record = reviewRecord(license);
  if (!record) notFound();

  const start = formStart(record.prefill, record.loader);
  const summary = draftSummary(record.prefill, record.loader);
  const currentStatus = (await readStatus(license)) ?? "pending";
  const crumbs = buildBreadcrumbList([
    { name: "StarlynnCare", url: canonicalFor("/") },
    { name: "Washington report review", url: canonicalFor("/internal/wa-review") },
    { name: license, url: canonicalFor(`/internal/wa-review/${license}`) },
  ]);

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <JsonLd objects={[crumbs]} />
      <Link
        href="/internal/wa-review"
        className="font-[family-name:var(--font-mono)] text-[12px] uppercase tracking-[0.08em]"
        style={{ color: "var(--color-teal)" }}
      >
        All letters
      </Link>
      <h1 className="mt-3 font-[family-name:var(--font-display)] text-[34px]">
        {license}
      </h1>
      <p className="mt-1 font-[family-name:var(--font-mono)] text-[12px]" style={{ color: "var(--color-ink-3)" }}>
        {record.queue.reason ?? "queued"} · {record.queue.posted_month ?? "month unknown"}
      </p>

      {license === ASIS_LICENSE && (
        <p
          className="mt-6 rounded-lg px-4 py-3 text-[15px]"
          style={{ background: "var(--color-rust-soft)", color: "var(--color-rust)" }}
        >
          {ASIS_COUNT_NOTE}
        </p>
      )}

      {record.queue.source_missing && (
        <p
          className="mt-6 rounded-lg px-4 py-3 text-[15px]"
          style={{ background: "var(--color-rust-soft)", color: "var(--color-ink)" }}
        >
          {MISSING_FILE_LABEL}
        </p>
      )}

      <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
        <section className="space-y-6">
          {record.queue.source_missing ? (
            <p className="text-[14px]" style={{ color: "var(--color-ink-3)" }}>
              The queued PDF address returns the DSHS 404 page. There is nothing to approve.
            </p>
          ) : (
            <>
              <a
                className="inline-block text-[14px]"
                style={{ color: "var(--color-teal)" }}
                href={`/internal/wa-review/pdf?license=${encodeURIComponent(license)}`}
                target="_blank"
                rel="noreferrer"
              >
                Open the PDF
              </a>
              <iframe
                title={`DSHS PDF for ${license}`}
                src={`/internal/wa-review/pdf?license=${encodeURIComponent(license)}`}
                className="h-[70vh] w-full rounded-xl border"
                style={{ borderColor: "var(--color-paper-rule)", background: "white" }}
              />
            </>
          )}
          <ReviewForm
            license={license}
            start={start}
            summaryDraft={summary}
            sourceMissing={record.queue.source_missing}
            closesCitedReport={record.prefill.letter_kind === "follow_up"}
            currentStatus={currentStatus}
          />
        </section>
        <PrefillBox prefill={record.prefill} />
      </div>
    </main>
  );
}
