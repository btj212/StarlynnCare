import { isCountableCitation } from "@/lib/facility/countableCitation";

/**
 * Citations behind a facility title, grouped the same way the headline count N
 * is grouped: countable deficiency rows on inspections inside the 3-year
 * window, plus a substantiated complaint with no deficiency row outside
 * California (that is how citationSummary counts N).
 */

/**
 * Title rows from deficiency rows the page already loaded.
 *
 * Returns [] when the window count is zero. Returns null when the count
 * failed, or when the loaded rows do not add up to that count, so the title
 * does not invent a visit or a year from a partial page. This does not read
 * the database.
 */
export function titleCitationRowsFromLoaded(input: {
  countFailed: boolean;
  windowDeficiencyCount: number;
  deficiencies: readonly { inspection_id: string; code: string | null }[];
  inspections: readonly { id: string; date: string }[];
}): TitleCitationInspection[] | null {
  if (input.countFailed) return null;
  if (!Number.isFinite(input.windowDeficiencyCount) || input.windowDeficiencyCount < 0) return null;
  if (input.windowDeficiencyCount === 0) return [];

  const dateById = new Map(input.inspections.map((row) => [row.id, row.date.slice(0, 10)]));
  const counts = new Map<string, number>();
  let counted = 0;
  for (const row of input.deficiencies) {
    if (!isCountableCitation(row.code)) continue;
    if (!dateById.has(row.inspection_id)) continue;
    counted += 1;
    counts.set(row.inspection_id, (counts.get(row.inspection_id) ?? 0) + 1);
  }
  if (counted !== input.windowDeficiencyCount) return null;

  const rows: TitleCitationInspection[] = [];
  for (const inspection of input.inspections) {
    const count = counts.get(inspection.id) ?? 0;
    if (count > 0) rows.push({ date: inspection.date.slice(0, 10), count });
  }
  return rows;
}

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
