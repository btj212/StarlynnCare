/**
 * Years of the hidden visits, the ones dated before the profile window.
 * A date on or after `windowStart` is on the page and is not part of the span.
 */
export function hiddenVisitYearSpan(
  dates: readonly string[],
  windowStart?: string,
): { oldest: number; newest: number } | null {
  let oldest: number | null = null;
  let newest: number | null = null;
  for (const date of dates) {
    const day = date.slice(0, 10);
    if (windowStart && day >= windowStart) continue;
    const match = /^(\d{4})/.exec(day);
    if (!match) continue;
    const year = Number(match[1]);
    if (oldest === null || year < oldest) oldest = year;
    if (newest === null || year > newest) newest = year;
  }
  if (oldest === null || newest === null) return null;
  return { oldest, newest };
}

/** The older-inspections footnote. Zero hides it. One year stays "from 2021". */
export function olderInspectionsHiddenNote(
  count: number,
  oldestYear: number,
  newestYear: number,
): { countLabel: string; tail: string; text: string } | null {
  if (!Number.isInteger(count) || count <= 0) return null;
  if (!Number.isInteger(oldestYear) || !Number.isInteger(newestYear)) return null;
  if (newestYear < oldestYear) return null;
  const noun = count === 1 ? "inspection" : "inspections";
  const verb = count === 1 ? "is" : "are";
  const span = oldestYear === newestYear ? `${oldestYear}` : `${oldestYear} to ${newestYear}`;
  const countLabel = `${count} older ${noun}`;
  const tail = ` from ${span} ${verb} not shown above.`;
  return { countLabel, tail, text: `${countLabel}${tail}` };
}
