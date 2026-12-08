import type { Metadata } from "next";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import { REPORT_DISCLAIMER } from "@/lib/legal/reportDisclaimer";
import { REVIEW_COOKIE, reviewCookieMatches, reviewPasswordConfigured } from "@/lib/wa-review/password";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  robots: { index: false, follow: false },
};

export default async function WaReviewGate({
  children,
}: {
  children: React.ReactNode;
}) {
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
  const jar = await cookies();
  if (!reviewCookieMatches(jar.get(REVIEW_COOKIE)?.value)) {
    redirect("/internal/wa-review/unlock");
  }
  return (
    <div
      className="min-h-screen"
      style={{ background: "var(--color-paper)", color: "var(--color-ink)" }}
    >
      {children}
      <p className="mx-auto max-w-3xl px-6 pb-10 text-[12px] leading-relaxed text-ink-4">
        {REPORT_DISCLAIMER}
      </p>
    </div>
  );
}
