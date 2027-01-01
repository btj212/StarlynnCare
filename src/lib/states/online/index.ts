/**
 * States loaded from the state's own website by `scrapers/new_state_ingest.py`.
 *
 * To add one: write `<XX>.ts` and add it to ONLINE_STATES. Nothing shows yet.
 * To switch one on: add its code to ONLINE_STATES_LIVE. Until then its pages
 * 404 and it is in no list, count or sitemap. See docs/NEW_STATE_PLAYBOOK.md.
 *
 * This folder imports types only, so any file may import it.
 */
import { AL } from "./AL";
import { FL } from "./FL";
import { NY } from "./NY";
import { VA } from "./VA";
import type { OnlineState } from "./types";

export type { OnlineState } from "./types";

export const ONLINE_STATES: Record<string, OnlineState> = { AL, FL, NY, VA };

export const ONLINE_STATES_LIVE: readonly string[] = [];

/** The state's record, by code or by slug. Null for every other state. */
export function onlineState(codeOrSlug: string | null | undefined): OnlineState | null {
  const key = (codeOrSlug ?? "").trim();
  return (
    ONLINE_STATES[key.toUpperCase()] ??
    Object.values(ONLINE_STATES).find((state) => state.slug === key.toLowerCase()) ??
    null
  );
}

/** Registered states that are switched on, in the order of the live list. */
export function liveOnlineStates(live: readonly string[] = ONLINE_STATES_LIVE): OnlineState[] {
  return live.flatMap((code) => ONLINE_STATES[code] ?? []);
}

/** Codes registered but not switched on. Their records are in the database and in no count. */
export function pendingOnlineStates(live: readonly string[] = ONLINE_STATES_LIVE): string[] {
  return Object.keys(ONLINE_STATES).filter((code) => !live.includes(code));
}

/** The state's own level on a citation. Null where the state publishes none. */
export function onlineLevel(
  stateCode: string | null | undefined,
  citation: { state_severity_raw?: string | null },
): NonNullable<OnlineState["severity"]>["levels"][number] | null {
  const raw = (citation.state_severity_raw ?? "").trim().toLowerCase();
  return onlineState(stateCode)?.severity?.levels.find((level) => level.raw.toLowerCase() === raw) ?? null;
}

/** The state behind a visit's `source_agency`, such as "NY-DOH". */
export function onlineStateForAgency(sourceAgency: string | null | undefined): OnlineState | null {
  return /^[A-Z]{2}-/.test(sourceAgency ?? "") ? onlineState((sourceAgency ?? "").slice(0, 2)) : null;
}

/** The state's file has no citation count for this visit. That is not a clean visit. */
export function visitCountNotStated(
  stateCode: string | null | undefined,
  visit: { total_deficiency_count: number | null },
): boolean {
  return visit.total_deficiency_count === null && onlineState(stateCode) !== null;
}

/**
 * What this state's zero leaves open, in brackets after a "no citations" phrase.
 * Empty for a state whose zero means what it says, and for every other state.
 */
export function zeroNoteAside(stateCode: string | null | undefined): string {
  const note = onlineState(stateCode)?.zeroNote?.replace(/\.$/, "");
  return note ? ` (${note})` : "";
}

/**
 * A state that publishes only the rule has citations and not findings. Every
 * other state gets the same words back.
 */
export function citationWords(stateCode: string | null | undefined, text: string): string {
  if (onlineState(stateCode)?.findingText !== "rule") return text;
  return text.replace(/\bfinding(s?)\b/g, "citation$1").replace(/\bFinding(s?)\b/g, "Citation$1");
}

export const COUNT_NOT_STATED = "The state\u2019s file doesn\u2019t say";

/**
 * "Last inspected May 2026" is wrong in a state whose dates are the day a report
 * was issued. Every other state gets the same words back.
 */
export function visitDateWords(stateCode: string | null | undefined, text: string): string {
  if (onlineState(stateCode)?.visitDate !== "report-issued") return text;
  return text
    .replace(/last (?:inspected|inspection|visit)\b/gi, (words) =>
      words.startsWith("L") ? "Last report issued" : "last report issued",
    )
    .replace(/last complaint investigation\b/gi, "Last complaint report issued")
    .replace(/, inspected (?=[A-Z])/g, ", report issued ");
}
