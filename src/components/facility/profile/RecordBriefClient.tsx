"use client";

import Link from "next/link";
import { REVIEW_HOME_KEY } from "@/lib/facility/contractReview";
import { useEffect, useRef, type ReactNode } from "react";
import {
  emitBriefFindingOpen,
  emitReviewOfferClick,
  emitReviewOfferView,
} from "@/lib/analytics/clarityEvents";

export function BriefFindingLink({
  href,
  target,
  className,
  children,
}: {
  href: string;
  target: "visit" | "state_report";
  className?: string;
  children: ReactNode;
}) {
  const external = target === "state_report";
  return (
    <a
      href={href}
      onClick={() => emitBriefFindingOpen(target)}
      className={className}
      {...(external ? { target: "_blank", rel: "noopener noreferrer" } : {})}
    >
      {children}
    </a>
  );
}

export function ReviewOfferLink({
  href,
  target,
  home,
  className,
  children,
}: {
  href: string;
  target: "request" | "sample";
  /** Carried to the request form, so it can name the home. */
  home?: { id: string; name: string };
  className?: string;
  children: ReactNode;
}) {
  function handleClick() {
    emitReviewOfferClick(target);
    if (!home) return;
    try {
      window.sessionStorage.setItem(REVIEW_HOME_KEY, JSON.stringify(home));
    } catch {
      // Storage can be off. The link still carries the home's id.
    }
  }
  return (
    <Link href={href} onClick={handleClick} className={className}>
      {children}
    </Link>
  );
}

/** Reports once when the review offer is on screen. */
export function ReviewOfferSeen({ className, children }: { className?: string; children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const node = ref.current;
    if (!node || typeof IntersectionObserver === "undefined") return;
    const observer = new IntersectionObserver(
      (entries) => {
        if (!entries.some((entry) => entry.isIntersecting)) return;
        emitReviewOfferView();
        observer.disconnect();
      },
      { threshold: 0.5 },
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, []);
  return (
    <div ref={ref} className={className}>
      {children}
    </div>
  );
}
