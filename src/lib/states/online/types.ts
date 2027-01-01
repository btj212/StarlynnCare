import type { FaqItem } from "@/lib/content/stateFaqs";

/**
 * Everything the site needs to say about one state whose records come from
 * `scrapers/new_state_ingest.py`. One file per state, registered in `index.ts`.
 *
 * Every sentence here is printed to families. Write only what the state's own
 * file supports: see `scrapers/states_online/<xx>.py` for what was read.
 */
export type OnlineState = {
  code: string;
  slug: string;
  name: string;

  // ── Who inspects ──
  /** "ADPH". Used inline, in titles and on source lines. */
  agencyShort: string;
  agencyLong: string;
  /** The state's public lookup page. */
  portalUrl: string;
  /** One line under the state's card: "Assisted living and specialty care assisted living". */
  homeTypes: string;

  // ── The homes ──
  /** Singular noun for any home: "state-licensed assisted living home". */
  homeNoun: string;
  /** Exact `facility_type` values the loader writes, and the license chip for each. Only these are listed. */
  facilityTypes: Record<string, string>;
  /** `license_status` values other than LICENSED. A value left out is printed as the state wrote it. */
  licenseStatuses?: Record<string, OnlineLicenseStatus>;
  /** First three digits of the state's ZIP codes, as ranges. */
  zip3: ReadonlyArray<readonly [number, number]>;
  /**
   * The state's own dementia care flag. Omit it when the state has none.
   * `basis` is a full sentence on a home's page. `explainer` is for list pages.
   */
  memoryCare?: { basis: string; chip: string; explainer: string };
  /** One or two sentences on the license types, for the city pages. */
  licenseExplainer: string;

  // ── The visits ──
  /**
   * "inspector": the file has what the inspector found.
   * "rule": the file has only the rule that was cited. It is never called a finding.
   */
  findingText: "inspector" | "rule";
  /** What the stored visit date is. Most states give the day of the visit. */
  visitDate: "visit" | "report-issued";
  /** What the state's visit types mean in plain words. A type left out is printed as the state wrote it. */
  visitTypes: Record<string, string>;
  /** Visit types that are a full license inspection, in the state's words. */
  routineVisit?: RegExp;
  /** A plan of correction is stored with the finding. */
  planOfCorrection: boolean;
  /**
   * The state's own levels, worst first. `raw` is the stored `state_severity_raw`.
   * Omit it when the state publishes no level. `serious` levels are the ones
   * stored as severity 3 or 4.
   */
  severity?: {
    levels: ReadonlyArray<{ raw: string; label: string; meaning: string | null; serious: boolean }>;
    /** The serious levels in a sentence: "Class I or Class II". */
    seriousTerm: string;
    explainer: string;
  };
  /** `source_url` values that are a search page, and not a report or the home's own page. */
  searchPages?: readonly string[];
  /** Hosts whose `source_url` opens the home's page, where the reader finds the visit by date. */
  homePageHosts?: readonly string[];

  // ── What the file leaves out ──
  /** One or two sentences above the visit list: what the record holds and what it doesn't. */
  recordNote: string;
  /**
   * Printed wherever a page would say a home has no citations, because this
   * state's zero does not mean the inspector found nothing.
   */
  zeroNote?: string;
  /** Further limits a family must know. Printed under the visit list and on the state page. */
  caveats: readonly string[];
  /** Source credit in the words the state asks for. `{date}` is the day the home's record was read. */
  sourceCredit: string;

  // ── The state page ──
  methodologySteps: ReadonlyArray<{ n: string; t: string; p: string }>;
  faqs: FaqItem[];
};

export type OnlineLicenseStatus = {
  label: string;
  /** "open" counts as licensed. "probation" shows the red badge. "other" is not listed. */
  means: "open" | "probation" | "other";
};
