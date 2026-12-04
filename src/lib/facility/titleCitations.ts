/**
 * Citations behind a facility title, grouped the same way the headline count N
 * is grouped: countable deficiency rows on inspections inside the 3-year
 * window, plus a substantiated complaint with no deficiency row outside
 * California (that is how citationSummary counts N).
 */

export type TitleCitationInspection = {
  /** ISO yyyy-mm-dd of one inspection in the profile window. */
  date: string;
  /** Citations on that inspection. */
  count: number;
};

/**
 * Null when the deficiency read failed. The title must not guess a year or a
 * visit from N alone.
 */
export function assembleTitleCitations(
  stateCode: string,
  deficiencyRows: TitleCitationInspection[] | null,
  substantiatedWithoutRowDates: readonly string[] | null,
): {
  citationsByInspection: TitleCitationInspection[];
  citationsByYear: Record<number, number>;
} | null {
  if (deficiencyRows == null || substantiatedWithoutRowDates == null) return null;
  const citationsByInspection: TitleCitationInspection[] = [];
  for (const row of deficiencyRows) {
    if (!Number.isFinite(row.count) || row.count <= 0) continue;
    citationsByInspection.push({ date: row.date.slice(0, 10), count: row.count });
  }
  if (stateCode.toUpperCase() !== "CA") {
    for (const date of substantiatedWithoutRowDates) {
      citationsByInspection.push({ date: date.slice(0, 10), count: 1 });
    }
  }
  const citationsByYear: Record<number, number> = {};
  for (const row of citationsByInspection) {
    const year = Number(row.date.slice(0, 4));
    if (!Number.isFinite(year)) continue;
    citationsByYear[year] = (citationsByYear[year] ?? 0) + row.count;
  }
  return { citationsByInspection, citationsByYear };
}
