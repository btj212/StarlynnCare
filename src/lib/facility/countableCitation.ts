/**
 * Survey header rows and comment-only rows are stored in `deficiencies`.
 * They are not citations. Displayed counts skip them.
 *
 * A null or empty code still counts. Uncoded rows are counted today, and
 * this helper does not change that. Oregon is the exception, and it is
 * not handled here: `isCountableCitation` has no state argument. Oregon
 * null-code rows were attached by a nearest-inspection guess and are
 * hidden by `isCountableCitationFor` / `countableCitationOrFilterFor` in
 * `orHold.ts`. Arizona, California, and Pennsylvania null-code rows still
 * count.
 *
 * Listing and sitemap eligibility stay on the raw rows. See
 * `regionsHubCount.ts` and `stateCityCounts.ts`.
 */

/** One letter, then 0000. F0000, M0000, K0000. */
export const HEADER_CITATION_CODE_PATTERN = /^[A-Z]0000$/;

/**
 * C0010 is a comment-only row. M9999 is an empty Oregon Administrative
 * Rules index block. Shared with the draft snapshot SQL and the tests.
 */
export const EXCLUDED_CITATION_CODES = ["C0010", "M9999"] as const;

/**
 * PostgREST `or` filter for a head count. Head counts cannot call
 * isCountableCitation. `NOT (code IN …)` drops NULL codes in SQL, so
 * `code.is.null` keeps an uncoded row in the count.
 *
 * `not.match` is `^[A-Z]0000$` (HEADER_CITATION_CODE_PATTERN). `like._0000`
 * is not used: it also matches the code 00000, which this helper counts.
 * Stored codes are already trimmed and uppercase, so the filter matches
 * the helper on the rows we hold.
 */
export const COUNTABLE_CITATION_OR_FILTER =
  "code.is.null,and(code.neq.C0010,code.neq.M9999,code.not.match.^[A-Z]0000$)";

const EXCLUDED = new Set<string>(EXCLUDED_CITATION_CODES);

export function isCountableCitation(code: string | null | undefined): boolean {
  if (code == null) return true;
  const normalized = code.trim().toUpperCase();
  if (normalized.length === 0) return true;
  if (EXCLUDED.has(normalized)) return false;
  if (HEADER_CITATION_CODE_PATTERN.test(normalized)) return false;
  return true;
}
