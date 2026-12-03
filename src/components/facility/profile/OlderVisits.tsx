"use client";

import { useState, type ReactNode } from "react";
import { PROFILE_VISIBLE_VISITS } from "@/lib/facility/citationWindow";

export const VISIBLE_VISITS = PROFILE_VISIBLE_VISITS;

/** Newest visits stay in the page. The rest render only after this control. */
export function OlderVisits({ count, children }: { count: number; children: ReactNode }) {
  const [open, setOpen] = useState(false);
  const n = Number.isFinite(count) ? count : 0;
  if (n <= 0) return null;
  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="mt-4 border-b border-rust pb-px font-[family-name:var(--font-mono)] text-[11.5px] uppercase tracking-[0.06em] text-rust"
      >
        Show {n} older {n === 1 ? "visit" : "visits"}
      </button>
    );
  }
  return <>{children}</>;
}
