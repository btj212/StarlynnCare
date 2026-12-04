/**
 * State slug ⇄ state code mapping for URL routing.
 *
 * The `facilities` table stores the 2-letter `state_code` (e.g. "CA"),
 * but the public URLs use the full-name slug (e.g. "california").
 * This file is the single source of truth for that conversion.
 *
 * Only states actively being published should be listed in
 * `COVERED_STATES` — everything else 404s at the /[state] level.
 */

export interface StateInfo {
  slug: string;
  code: string;
  name: string;
}

export const STATES: ReadonlyArray<StateInfo> = [
  { slug: "california", code: "CA", name: "California" },
  /** Scaffolded for ingest + routing — hubs ship when publishable TX rows exist. */
  { slug: "texas", code: "TX", name: "Texas" },
  { slug: "oregon", code: "OR", name: "Oregon" },
  { slug: "minnesota", code: "MN", name: "Minnesota" },
  { slug: "washington", code: "WA", name: "Washington" },
  { slug: "utah", code: "UT", name: "Utah" },
  { slug: "illinois", code: "IL", name: "Illinois" },
  { slug: "pennsylvania", code: "PA", name: "Pennsylvania" },
  { slug: "arizona", code: "AZ", name: "Arizona" },
  { slug: "missouri", code: "MO", name: "Missouri" },
  { slug: "colorado", code: "CO", name: "Colorado" },
];

/**
 * States kept off the public site.
 * To publish Texas again, remove "TX" from this list. That one edit
 * restores the Texas pages, the footer, the sitemap, and the state lists.
 */
export const HIDDEN_STATE_CODES = ["TX"] as const;

/** True for "texas", "tx", or "TX". */
export function isHiddenState(slugOrCode: string): boolean {
  const raw = slugOrCode.trim().toLowerCase();
  if (!raw) return false;
  return HIDDEN_STATE_CODES.some((code) => {
    const state = STATES.find((item) => item.code === code);
    return raw === code.toLowerCase() || state?.slug === raw;
  });
}

/**
 * Public URLs that should 404 while their state is hidden.
 * Covers /texas, /texas/*, /tx, /tx/*, /api/facilities/texas*, and any sitemap path for that state.
 */
export function isHiddenPublicPath(pathname: string): boolean {
  const path = (pathname.split("?")[0] ?? pathname).toLowerCase();
  const parts = path.split("/").filter(Boolean);
  if (parts.length === 0) return false;
  if (isHiddenState(parts[0] ?? "")) return true;
  if (parts[0] === "api" && parts[1] === "facilities" && parts[2]) {
    const segment = parts[2];
    if (isHiddenState(segment)) return true;
    return HIDDEN_STATE_CODES.some((code) => {
      const state = STATES.find((item) => item.code === code);
      return state ? segment.startsWith(state.slug) : false;
    });
  }
  if (!path.includes("sitemap")) return false;
  return HIDDEN_STATE_CODES.some((code) => {
    const state = STATES.find((item) => item.code === code);
    if (!state) return false;
    if (path.includes(state.slug)) return true;
    const token = code.toLowerCase();
    return new RegExp(`(?:^|[^a-z])${token}(?:[^a-z]|$)`).test(path);
  });
}

/** States with at least one publishable facility — used by the home page + sitemap. Hidden states are left out. */
const COVERED_STATE_LIST: ReadonlyArray<StateInfo> = [
  { slug: "california", code: "CA", name: "California" },
  { slug: "texas", code: "TX", name: "Texas" },
  { slug: "oregon", code: "OR", name: "Oregon" },
  { slug: "washington", code: "WA", name: "Washington" },
  { slug: "minnesota", code: "MN", name: "Minnesota" },
  { slug: "utah", code: "UT", name: "Utah" },
  { slug: "illinois", code: "IL", name: "Illinois" },
  { slug: "pennsylvania", code: "PA", name: "Pennsylvania" },
  { slug: "arizona", code: "AZ", name: "Arizona" },
  { slug: "missouri", code: "MO", name: "Missouri" },
  { slug: "colorado", code: "CO", name: "Colorado" },
];

export const COVERED_STATES: ReadonlyArray<StateInfo> = COVERED_STATE_LIST.filter(
  (state) => !isHiddenState(state.code),
);

/** Footer sentence. The space before "against" stays inside the string. */
export function footerCareHomesSentence(stateNames: readonly string[]): string {
  return `We index licensed care homes in ${stateNames.join(", ")} against each state's own public inspection record.`;
}

export function stateFromSlug(slug: string): StateInfo | null {
  const match = STATES.find((s) => s.slug === slug.toLowerCase());
  return match ?? null;
}

export function stateFromCode(code: string): StateInfo | null {
  const match = STATES.find((s) => s.code === code.toUpperCase());
  return match ?? null;
}
