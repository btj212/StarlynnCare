/**
 * Per-state facility profile configuration.
 *
 * Every section component consumes a `StateProfileConfig` through the
 * normalized `FacilityProfile` shape — none import from state-specific
 * modules directly. To add a new state, create
 * `src/lib/states/{STATE_CODE}/{rulebook,severity,formatters}.ts`
 * and register the result in `getStateProfileConfig` below.
 *
 * See docs/FACILITY_PROFILE_ARCHITECTURE.md for the full runbook.
 */

import type { Deficiency } from "@/lib/types";
import { onlineLevel, onlineState, type OnlineState } from "@/lib/states/online";

// ─────────────────────────────────────────────────────────────────
// Types
// ─────────────────────────────────────────────────────────────────

export type SeverityTone = "danger" | "warn" | "info" | "ok" | "mute";

export type RuleIcon =
  | "training"
  | "staff"
  | "health"
  | "report"
  | "enforce";

export interface Rule {
  id: string;
  icon: RuleIcon;
  question: string;
  /** Full regulation citation shown in the mono chip, e.g. "22 CCR §87705 / HSC §1569.625" */
  regCite: string;
  /** Plain-language paragraph shown when card is expanded. */
  plain: string;
  /** The "Ask on tour" question shown in the indented aside. */
  ask: string;
  /**
   * Regex tested against `deficiency.code` to compute the amber "Cited <Mon YYYY>" pill.
   * Omit to never show the pill for this rule.
   */
  codePattern?: RegExp;
}

export interface StateProfileConfig {
  /** Two-letter state code, e.g. "CA". */
  code: string;
  /** Short agency name used inline, e.g. "CDSS". */
  agencyShort: string;
  /** Full agency label used in footers and source lines. */
  agencyLong: string;
  /**
   * Prefix prepended to deficiency.code in the "Download original" citation block.
   * E.g. "22 CCR §" → "22 CCR §87705(c)(5)".
   */
  citationPrefix: string;
  /**
   * How many months back the peer-comparison window covers.
   * Matches the window used by `facility_snapshot` SQL.
   * Default: 36.
   */
  inspectionWindowMonths: number;
  /**
   * How many months back the 24-month timeline rail covers.
   * Matches `trajectory_series` in `facility_snapshot`.
   * Default: 24.
   */
  timelineWindowMonths: number;
  /**
   * Map a raw `Deficiency` row to the chip the state uses on the public record.
   * Return `null` to omit the chip entirely (row still shows, just without a tag).
   */
  formatSeverityTag: (d: Deficiency) => { label: string; tone: SeverityTone } | null;
  /**
   * Return the form name shown in "Download original <form> →" links.
   * Return `null` to hide the download link for this deficiency.
   */
  formNameForDeficiency: (d: Deficiency) => string | null;
  /**
   * Ordered list of regulatory rule cards shown in § 04 · The Rulebook.
   * Export `[]` for states whose rules are not yet written.
   * Section hides entirely when this is empty.
   */
  rulebook: Rule[];
  /**
   * URL of the state regulator's public portal (optional).
   * Surfaced as a "View on regulator portal" link in footnotes when present.
   */
  regulatorPortalUrl?: string;
  /**
   * True when `deficiency.description` holds the verbatim text of the cited
   * regulation (the rule) rather than the inspector's specific finding.
   * MO is the current case: the FOIA Excel only carried per-TAG standard text,
   * not the Statement of Deficiencies narrative. When set, the UI labels the
   * block "Regulation cited" and notes the specific finding is in the official
   * report — unless a real `inspector_narrative` has since been ingested.
   */
  deficiencyTextIsRuleOnly?: boolean;
  /** One or two sentences on what the state's file holds and leaves out. Printed above the visit list. */
  recordNote?: string;
  /**
   * Stored follow-up for a finding. Omit it and the profile shows nothing extra,
   * including states whose column is a stub or a parser artifact.
   * `label` is the heading for plan or follow-up text of at least 40 characters.
   * `showStatus` is only for a column the state itself uses as corrected or not.
   * `showFine` reads `civil_money_penalty` and hides a missing or zero amount.
   */
  followUp?: {
    label?: string;
    showStatus?: boolean;
    showFine?: boolean;
  };
  /**
   * Scope×severity heatmap on the profile. `cms` is the federal A–L grid
   * (nursing homes only). `cdphe` is Colorado Level A–E. Omit it for
   * state-licensed ALF / AFH pages — those systems do not use CMS A–L.
   */
  scopeSeverityScale?: "cms" | "cdphe";
}

/**
 * Returns the correct agency short/long labels for a single inspection row.
 *
 * Some states (notably Utah) mix federal CMS nursing-home data with state ALF
 * data in the same facility profile.  The DB stores `source_agency` ("CMS",
 * "UT-CCL", "WA-DSHS", etc.) on each inspection row so we can surface the
 * right label instead of always showing the state regulator abbreviation.
 */
export function agencyLabelForInspection(
  insp: { source_agency: string | null },
  cfg: StateProfileConfig,
): { short: string; long: string } {
  if (insp.source_agency === "CMS") {
    return { short: "CMS", long: "Centers for Medicare & Medicaid Services" };
  }
  return { short: cfg.agencyShort, long: cfg.agencyLong };
}

// ─────────────────────────────────────────────────────────────────
// State registrations (import from per-state modules)
// ─────────────────────────────────────────────────────────────────

import { caProfileConfig } from "./CA/profileConfig";
import { txProfileConfig } from "./TX/profileConfig";
import { orProfileConfig } from "./OR/profileConfig";
import { waProfileConfig, waNhProfileConfig } from "./WA/profileConfig";
import { mnProfileConfig } from "./MN/profileConfig";
import { utProfileConfig } from "./UT/profileConfig";
import { ilProfileConfig } from "./IL/profileConfig";
import { paNhProfileConfig, paProfileConfig } from "./PA/profileConfig";
import { azProfileConfig } from "./AZ/profileConfig";
import { moProfileConfig } from "./MO/profileConfig";
import { coAlrProfileConfig, coNhProfileConfig } from "./CO/profileConfig";

const STATE_CONFIGS: Record<string, StateProfileConfig> = {
  CA: caProfileConfig,
  TX: txProfileConfig,
  OR: orProfileConfig,
  WA: waProfileConfig,
  MN: mnProfileConfig,
  UT: utProfileConfig,
  IL: ilProfileConfig,
  PA: paProfileConfig,
  AZ: azProfileConfig,
  MO: moProfileConfig,
  CO: coAlrProfileConfig,
};

/**
 * The type string `getStateProfileConfig` should see.
 * Washington and Colorado nursing homes are stored as "NH" on their own columns.
 * Pennsylvania nursing homes are stored as facility_type "Nursing Home"
 * (CMS directory ingest). Personal care leaves that column null.
 */
export function profileFacilityType(facility: {
  state_code: string;
  facility_type?: string | null;
  wa_facility_type?: string | null;
  co_care_setting?: string | null;
}): string | null {
  const state = facility.state_code.toUpperCase();
  if (state === "PA") return facility.facility_type ?? null;
  if (state === "CO" && facility.co_care_setting === "NH") return "NH";
  return facility.wa_facility_type ?? null;
}

/**
 * Returns the profile config for the given state code.
 * Washington and Colorado nursing homes pass "NH".
 * Pennsylvania nursing homes pass facility_type "Nursing Home".
 * Falls back to a safe no-op config if the state is not registered.
 */
export function getStateProfileConfig(
  stateCode: string,
  facilityType?: string | null,
): StateProfileConfig {
  const upper = stateCode.toUpperCase();
  if (upper === "WA" && facilityType === "NH") return waNhProfileConfig;
  if (upper === "CO" && facilityType === "NH") return coNhProfileConfig;
  if (upper === "PA" && (facilityType === "Nursing Home" || facilityType === "NH")) {
    return paNhProfileConfig;
  }
  const online = onlineState(upper);
  if (online) return onlineProfileConfig(online);
  return STATE_CONFIGS[upper] ?? makeNullConfig(upper);
}

/** A state loaded from its own website. Everything comes from its one file in `online/`. */
function onlineProfileConfig(state: OnlineState): StateProfileConfig {
  return {
    code: state.code,
    agencyShort: state.agencyShort,
    agencyLong: state.agencyLong,
    citationPrefix: "",
    inspectionWindowMonths: 36,
    timelineWindowMonths: 24,
    formatSeverityTag: (d) => {
      const level = onlineLevel(state.code, d);
      return level ? { label: level.label, tone: level.serious ? "danger" : "info" } : null;
    },
    formNameForDeficiency: () => null,
    regulatorPortalUrl: state.portalUrl,
    rulebook: [],
    recordNote: state.recordNote,
    deficiencyTextIsRuleOnly: state.findingText === "rule",
    ...(state.planOfCorrection ? { followUp: { label: "The home\u2019s plan of correction" } } : {}),
  };
}

/** Minimal safe config for unregistered states — no rules, no chips, no form names. */
function makeNullConfig(code: string): StateProfileConfig {
  return {
    code,
    agencyShort: "State regulator",
    agencyLong: `${code} state regulatory agency`,
    citationPrefix: "",
    inspectionWindowMonths: 36,
    timelineWindowMonths: 24,
    formatSeverityTag: (d) => {
      const raw = d.state_severity_raw ?? d.class;
      if (!raw) return null;
      return { label: raw, tone: "info" };
    },
    formNameForDeficiency: () => null,
    rulebook: [],
  };
}
