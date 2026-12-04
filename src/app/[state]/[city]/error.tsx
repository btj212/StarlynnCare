"use client";

/**
 * Shared boundary for the city hub, the facility profile, and the inspections
 * page. A failed ISR render throws before those pages can print their notice.
 * This is the message a visitor sees when that throw reaches the boundary.
 */
export default function CitySegmentError({
  error,
  reset,
  unstable_retry,
}: {
  error: Error & { digest?: string };
  reset: () => void;
  unstable_retry: () => void;
}) {
  void error;
  void reset;
  void unstable_retry;
  return (
    <main className="bg-paper px-6 py-24 text-ink md:px-8">
      <p className="mx-auto max-w-[40rem] font-[family-name:var(--font-display)] text-[1.75rem] leading-snug">
        Inspection records could not be loaded right now. Please check back shortly.
      </p>
    </main>
  );
}
