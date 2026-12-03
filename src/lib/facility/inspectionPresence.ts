/**
 * One definition of an inspection file.
 *
 * Any row in `inspections` for the facility counts, including a row with
 * no date. A dated-on-or-before-today filter is not this check. A count
 * that failed to load is not zero: callers throw instead of treating the
 * miss as an empty file.
 */

/** SQL for `facilities.id`. The recompute UPDATE and the snapshot peer sets use it. */
export const ANY_INSPECTION_EXISTS_SQL =
  "EXISTS (SELECT 1 FROM inspections any_inspection WHERE any_inspection.facility_id = facilities.id)";

/** True when the count is a loaded number greater than zero. Unknown is not an empty file. */
export function hasAnyInspection(inspectionCount: number | null | undefined): boolean {
  return typeof inspectionCount === "number" && inspectionCount > 0;
}

/**
 * The count query succeeded. An error, or a missing count, throws.
 * The page must not turn that into "No inspection data available",
 * "0 inspections", or an empty-window sentence.
 */
export function inspectionCountFromQuery(result: {
  count: number | null;
  error: { message: string } | null;
}): number {
  if (result.error || result.count == null) {
    throw new Error(result.error?.message ?? "Inspection count failed");
  }
  return result.count;
}

/**
 * The short inspection list loaded. An error throws.
 * A successful empty list is empty. An error is not an empty list.
 */
export function inspectionListFromQuery<T>(result: {
  data: T[] | null;
  error: { message: string } | null;
}): T[] {
  if (result.error) {
    throw new Error(result.error.message || "Inspection list failed");
  }
  return result.data ?? [];
}
