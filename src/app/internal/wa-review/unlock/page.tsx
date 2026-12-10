import type { Metadata } from "next";
import { REPORT_DISCLAIMER } from "@/lib/legal/reportDisclaimer";
import { canonicalFor } from "@/lib/seo/canonical";
import { unlockReview } from "@/app/internal/wa-review/actions";
import { reviewPasswordConfigured } from "@/lib/wa-review/password";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Washington report review",
  robots: { index: false, follow: false },
  alternates: { canonical: canonicalFor("/internal/wa-review/unlock") },
};

type Props = { searchParams: Promise<{ error?: string }> };

export default async function WaReviewUnlockPage({ searchParams }: Props) {
  const { error } = await searchParams;
  if (!reviewPasswordConfigured()) {
    return (
      <main
        className="min-h-screen px-6 py-16"
        style={{ background: "var(--color-paper)", color: "var(--color-ink)" }}
      >
        <p className="mx-auto max-w-lg text-[16px] leading-relaxed">
          This review is closed until WA_REVIEW_PASSWORD is set on the server.
        </p>
        <p className="mx-auto mt-8 max-w-lg text-[12px] leading-relaxed text-ink-4">
          {REPORT_DISCLAIMER}
        </p>
      </main>
    );
  }

  return (
    <main
      className="flex min-h-screen flex-col items-center justify-center gap-8 px-6"
      style={{ background: "var(--color-paper)" }}
    >
      <form
        action={unlockReview}
        className="w-full max-w-[380px] rounded-xl border px-8 py-8"
        style={{ borderColor: "var(--color-paper-rule)", background: "var(--color-paper-2)" }}
      >
        <h1
          className="font-[family-name:var(--font-display)] text-[28px]"
          style={{ color: "var(--color-ink)" }}
        >
          Washington report review
        </h1>
        <p className="mt-2 mb-6 text-[14px]" style={{ color: "var(--color-ink-3)" }}>
          Enter the review password.
        </p>
        <input
          type="password"
          name="password"
          autoFocus
          autoComplete="current-password"
          className="mb-3 w-full rounded-lg border px-4 py-3 text-[15px] outline-none"
          style={{
            borderColor: error ? "var(--color-rust)" : "var(--color-paper-rule)",
            background: "var(--color-paper)",
            color: "var(--color-ink)",
          }}
        />
        {error && (
          <p className="mb-3 text-[13px]" style={{ color: "var(--color-rust)" }}>
            That password did not match.
          </p>
        )}
        <button
          type="submit"
          className="w-full rounded-lg px-4 py-3 text-[15px] text-white"
          style={{ background: "var(--color-ink)" }}
        >
          Continue
        </button>
      </form>
      <p className="max-w-[42ch] text-center text-[12px] leading-relaxed text-ink-4">
        {REPORT_DISCLAIMER}
      </p>
    </main>
  );
}
