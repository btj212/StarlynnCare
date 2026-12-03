/**
 * A missing peer figure is a neutral line. A real figure is not printed as a
 * place in line. A letter is available only when both the letter and the
 * composite number are real, and the page does not print that letter.
 */

export const NO_PEER_COMPARISON = "No peer comparison";

function finiteNumber(value: number | null | undefined): number | null {
  if (typeof value !== "number" || !Number.isFinite(value)) return null;
  return value;
}

/** Null when the figure is a real number. Otherwise the neutral line. */
export function peerPercentileNote(value: number | null | undefined): string | null {
  if (finiteNumber(value) != null) return null;
  return NO_PEER_COMPARISON;
}

/**
 * A letter only when the stored letter and the composite are both real.
 * Callers do not print this. A missing letter or composite stays blank.
 */
export function visibleGradeLetter(
  grade: string | null | undefined,
  composite: number | null | undefined,
): string | null {
  if (finiteNumber(composite) == null) return null;
  if (typeof grade !== "string") return null;
  const letter = grade.trim();
  if (!/^[ABCDF][−-]?$/.test(letter)) return null;
  return letter;
}

export type MetricCellDisplay = {
  label: string;
  value: string | null;
  caption: string | null;
  note: string | null;
};

/** What a profile score cell prints. Missing numbers never become NaN. */
export function metricCellDisplay(input: {
  label: string;
  value: number | null | undefined;
  peerMedian: number | null | undefined;
  caption: string;
  percentile: number | null | undefined;
}): MetricCellDisplay {
  const value = finiteNumber(input.value);
  const peerMedian = finiteNumber(input.peerMedian);
  const note = peerPercentileNote(input.percentile);
  if (value == null || peerMedian == null) {
    return {
      label: input.label,
      value: null,
      caption: null,
      note: note ?? NO_PEER_COMPARISON,
    };
  }
  return {
    label: input.label,
    value: value.toFixed(2),
    caption: `${input.caption} ${peerMedian.toFixed(2)}`,
    note,
  };
}

/** Card lines. A missing figure adds the neutral line once. The letter is not included. */
export function cardScoreLines(input: {
  lines: readonly string[];
  percentiles: ReadonlyArray<number | null | undefined>;
}): string[] {
  const lines = input.lines.filter((line) => line.trim().length > 0);
  const missing = input.percentiles.some((value) => peerPercentileNote(value) != null);
  if (missing && !lines.includes(NO_PEER_COMPARISON)) {
    return [...lines, NO_PEER_COMPARISON];
  }
  return lines;
}

/**
 * The words a card or cell shows. A letter is never included: the page does
 * not print a grade badge, so a missing letter cannot become text.
 */
export function renderedScoreText(input: {
  cells: MetricCellDisplay[];
  cardLines: readonly string[];
  grade: string | null | undefined;
  composite: number | null | undefined;
}): string {
  const cellText = input.cells
    .flatMap((cell) => [cell.label, cell.value, cell.caption, cell.note])
    .filter((part): part is string => part != null);
  void visibleGradeLetter(input.grade, input.composite);
  return [...cellText, ...input.cardLines].join("\n");
}
