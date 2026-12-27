"use client";

import { useEffect, useState, type ReactNode } from "react";
import { olderVisitToggleLabel } from "@/lib/facility/olderVisits";

/** Newest visits stay in the page. The rest render only after this control. */
export function OlderVisits({
  count,
  visitIds,
  children,
}: {
  count: number;
  /** Visits behind the control. A link to one of them opens it. */
  visitIds?: string[];
  children: ReactNode;
}) {
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!visitIds?.length) return;
    function openForLink() {
      const id = window.location.hash.replace(/^#inspection-/, "");
      if (!visitIds?.includes(id)) return;
      setOpen(true);
      // The visit is in the page only after this render.
      requestAnimationFrame(() => document.getElementById(`inspection-${id}`)?.scrollIntoView());
    }
    openForLink();
    window.addEventListener("hashchange", openForLink);
    return () => window.removeEventListener("hashchange", openForLink);
  }, [visitIds]);

  const label = olderVisitToggleLabel(count);
  if (!label) return null;
  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="mt-4 border-b border-rust pb-px font-[family-name:var(--font-mono)] text-[11.5px] uppercase tracking-[0.06em] text-rust"
      >
        {label}
      </button>
    );
  }
  return <>{children}</>;
}
