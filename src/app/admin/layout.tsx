import { ClerkProvider, UserButton } from "@clerk/nextjs";
import type { Metadata } from "next";
import Link from "next/link";
import { REPORT_DISCLAIMER } from "@/lib/legal/reportDisclaimer";

// Audit L5 — belt-and-suspenders: middleware redirects unauthenticated
// users, and robots.txt disallows /admin, but emit a noindex header in
// case either fails open.
export const metadata: Metadata = {
  robots: { index: false, follow: false },
};

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return (
    <ClerkProvider>
    <div className="min-h-screen bg-gray-50">
      <header className="border-b border-gray-200 bg-white px-6 py-3">
        <div className="mx-auto flex max-w-5xl items-center justify-between">
          <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
            <Link href="/" className="text-sm font-semibold text-navy">
              StarlynnCare
            </Link>
            <span className="text-gray-300">|</span>
            <Link
              href="/admin/reviews"
              className="text-sm font-medium text-slate hover:text-ink"
            >
              Review moderation
            </Link>
            <Link
              href="/admin/hub-content"
              className="text-sm font-medium text-slate hover:text-ink"
            >
              Hub content
            </Link>
            <Link
              href="/admin/articles"
              className="text-sm font-medium text-slate hover:text-ink"
            >
              Articles
            </Link>
            <Link
              href="/admin/mc-review"
              className="text-sm font-medium text-slate hover:text-ink"
            >
              MC Review
            </Link>
            <Link
              href="/admin/compliance"
              className="text-sm font-medium text-slate hover:text-ink"
            >
              Compliance
            </Link>
            <Link
              href="/admin/watchers"
              className="text-sm font-medium text-slate hover:text-ink"
            >
              Watchers
            </Link>
            <Link
              href="/admin/prr-queue"
              className="text-sm font-medium text-slate hover:text-ink"
            >
              PRR Queue
            </Link>
            <Link
              href="/admin/submissions"
              className="text-sm font-medium text-slate hover:text-ink"
            >
              Submissions
            </Link>
            <Link
              href="/admin/promises"
              className="text-sm font-medium text-slate hover:text-ink"
            >
              Promises
            </Link>
          </div>
          <UserButton />
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-6 py-10">{children}</main>
      <p className="mx-auto max-w-5xl px-6 pb-8 text-[12px] leading-relaxed text-ink-4">
        {REPORT_DISCLAIMER}
      </p>
    </div>
    </ClerkProvider>
  );
}
