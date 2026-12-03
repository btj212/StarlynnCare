import { PROFILE_VISIBLE_VISITS } from "@/lib/facility/citationWindow";

/**
 * How many older visits the Show control should name.
 *
 * Prefer the exact head count minus the visits already rendered. When either
 * of those is missing or not finite, use the loaded visits that are not
 * shown. Zero hides the control. The result is a non-negative integer.
 */
export function olderVisitCount(total: unknown, shown: unknown, loadedNotShown: unknown): number {
  const head = finiteCount(total);
  const rendered = finiteCount(shown);
  const raw = head !== null && rendered !== null ? head - rendered : finiteCount(loadedNotShown);
  if (raw === null) return 0;
  return Math.max(0, Math.trunc(raw));
}

/** The existing Show control sentence, or null when the control stays hidden. */
export function olderVisitToggleLabel(count: unknown): string | null {
  const n = finiteCount(count);
  if (n === null) return null;
  const whole = Math.max(0, Math.trunc(n));
  if (whole <= 0) return null;
  return `Show ${whole} older ${whole === 1 ? "visit" : "visits"}`;
}

/**
 * Split the visits this page loaded. The head count is that loaded list.
 * Window visits the profile did not load stay on the full-record link
 * (`olderWindowVisits`) and are not added here, because this control can
 * only open rows it was given.
 */
export function listedOlderVisits<T>(visits: readonly T[]): {
  shown: T[];
  older: T[];
  count: number;
} {
  const shown = visits.slice(0, PROFILE_VISIBLE_VISITS);
  const older = visits.slice(PROFILE_VISIBLE_VISITS);
  return {
    shown,
    older,
    count: olderVisitCount(visits.length, shown.length, older.length),
  };
}

function finiteCount(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}
