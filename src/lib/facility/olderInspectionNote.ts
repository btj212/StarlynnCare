/**
 * The older-inspections footnote. Zero hides it.
 * One year is all this sentence names; there is no year range.
 */
export function olderInspectionsHiddenNote(
  count: number,
  oldestYear: number,
): { countLabel: string; tail: string; text: string } | null {
  if (!Number.isInteger(count) || count <= 0) return null;
  if (!Number.isInteger(oldestYear)) return null;
  const noun = count === 1 ? "inspection" : "inspections";
  const verb = count === 1 ? "is" : "are";
  const countLabel = `${count} older ${noun}`;
  const tail = ` from ${oldestYear} ${verb} not shown above.`;
  return { countLabel, tail, text: `${countLabel}${tail}` };
}
