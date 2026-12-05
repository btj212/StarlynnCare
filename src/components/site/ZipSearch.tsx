"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { emitZipSearchSubmit } from "@/lib/analytics/gtagEvents";
import { normalizeZip } from "@/lib/search/zipLookup";

type ZipLookupResponse = {
  covered?: boolean;
  path?: string | null;
  stateName?: string | null;
  stateSlug?: string | null;
};

export function ZipSearch({
  variant = "default",
}: {
  variant?: "default" | "editorial" | "mobileShell";
}) {
  const router = useRouter();
  const [zip, setZip] = useState("");
  const [status, setStatus] = useState<"idle" | "searching" | "not-covered">("idle");
  const [notCovered, setNotCovered] = useState<{ name: string; slug: string } | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const clean = zip.trim();
    if (!clean || status === "searching") return;

    const fiveDigit = normalizeZip(clean);
    if (fiveDigit && /^\d/.test(clean)) {
      setStatus("searching");
      try {
        const res = await fetch(`/api/zip-lookup?zip=${encodeURIComponent(fiveDigit)}`);
        const data = (await res.json()) as ZipLookupResponse;
        if (res.ok && data.covered && data.path) {
          emitZipSearchSubmit({ zip: fiveDigit });
          router.push(data.path);
          return;
        }
        setNotCovered(
          data.stateName && data.stateSlug
            ? { name: data.stateName, slug: data.stateSlug }
            : null,
        );
        setStatus("not-covered");
      } catch {
        setNotCovered(null);
        setStatus("not-covered");
      }
      return;
    }

    const { resolveLocationQuery } = await import("@/lib/search/resolveLocationQuery");
    const cityDest = resolveLocationQuery(clean);
    if (cityDest) {
      emitZipSearchSubmit({ zip: clean });
      router.push(cityDest);
      return;
    }

    setNotCovered(null);
    setStatus("not-covered");
  }

  const notCoveredLink = notCovered
    ? { href: `/${notCovered.slug}`, label: `browse ${notCovered.name}` }
    : { href: "/states", label: "browse covered states" };

  if (variant === "mobileShell") {
    return (
      <div className="w-full min-w-0 space-y-2">
        <form onSubmit={handleSubmit} className="m-search w-full min-w-0" style={{ borderRadius: 0, fontSize: 16 }}>
          <input
            type="text"
            inputMode="text"
            autoComplete="off"
            value={zip}
            onChange={(e) => {
              setZip(e.target.value);
              setStatus("idle");
            }}
            placeholder="Enter ZIP or city"
            className="min-h-[48px] border-0 bg-transparent px-3.5 font-[family-name:var(--font-sans)] text-ink placeholder:text-ink-4 outline-none"
            aria-label="ZIP or city"
            style={{ background: "var(--color-paper)" }}
          />
          <button
            type="submit"
            className="min-h-[48px] min-w-[44px] border-0 px-4 font-medium text-[14px] font-[family-name:var(--font-sans)] inline-flex items-center justify-center gap-1.5"
            style={{ background: "var(--color-ink)", color: "var(--color-paper)" }}
          >
            Search <span aria-hidden>→</span>
          </button>
        </form>
        {status === "not-covered" && (
          <p className="font-[family-name:var(--font-mono)] text-[11px] text-ink-3 tracking-[0.04em] px-0.5">
            ZIP or city not in coverage yet —{" "}
            <Link href={notCoveredLink.href} className="text-rust underline underline-offset-2">
              {notCoveredLink.label}
            </Link>
            .
          </p>
        )}
      </div>
    );
  }

  if (variant === "editorial") {
    return (
      <div className="space-y-2">
        <form
          onSubmit={handleSubmit}
          className="flex w-full max-w-[460px] min-w-0 flex-col gap-0 rounded-[18px] border border-clearing-rule-2 bg-clearing-card p-2.5 shadow-[var(--shadow-hero-search)] sm:flex-row sm:items-stretch"
          style={{ fontSize: 16 }}
        >
          <input
            type="text"
            inputMode="text"
            autoComplete="off"
            value={zip}
            onChange={(e) => {
              setZip(e.target.value);
              setStatus("idle");
            }}
            placeholder="Enter a city or ZIP code"
            className="w-full min-w-0 flex-1 rounded-[10px] border-0 bg-transparent px-4 py-3.5 font-[family-name:var(--font-sans)] text-ink outline-none placeholder:text-ink-4 sm:px-[18px] sm:py-3.5"
            aria-label="City or ZIP code"
          />
          <button
            type="submit"
            className="flex w-full shrink-0 items-center justify-center gap-2 rounded-xl border-0 bg-teal px-6 py-3.5 text-[14px] font-semibold text-white transition-colors hover:bg-teal-deep sm:w-auto sm:px-6 sm:text-[15px]"
          >
            Find facilities <span aria-hidden>→</span>
          </button>
        </form>
        {status === "not-covered" && (
          <p className="font-[family-name:var(--font-sans)] text-[13px] tracking-[0.02em] text-ink-3">
            City or ZIP not covered yet —{" "}
            <Link href={notCoveredLink.href} className="text-teal underline underline-offset-2 hover:text-rust">
              {notCoveredLink.label}
            </Link>
            .
          </p>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <form onSubmit={handleSubmit} className="flex gap-2">
        <input
          type="text"
          inputMode="text"
          autoComplete="off"
          value={zip}
          onChange={(e) => {
            setZip(e.target.value);
            setStatus("idle");
          }}
          placeholder="Enter a city or ZIP code"
          className="w-40 rounded-md border border-sc-border bg-white px-4 py-3 text-sm text-ink placeholder:text-muted shadow-sm focus:outline-none focus:ring-2 focus:ring-teal/40 focus:border-teal transition"
          aria-label="City or ZIP code"
        />
        <button
          type="submit"
          className="inline-flex items-center justify-center rounded-md bg-teal px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-mid whitespace-nowrap"
        >
          Search your area →
        </button>
      </form>

      {status === "not-covered" && (
        <p className="text-xs text-muted">
          We don&apos;t cover that city or ZIP yet —{" "}
          <Link
            href={notCoveredLink.href}
            className="text-teal underline underline-offset-2 hover:text-teal-mid"
          >
            {notCoveredLink.label}
          </Link>
          {" "}
          or{" "}
          <a
            href="mailto:hello@starlynncare.com"
            className="text-teal underline underline-offset-2 hover:text-teal-mid"
          >
            request your area
          </a>
          .
        </p>
      )}

      {status === "idle" && (
        <p className="text-xs text-muted">Enter a city or ZIP in a covered state</p>
      )}
    </div>
  );
}
