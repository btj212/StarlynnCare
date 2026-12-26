import { careSettingCopy } from "@/lib/city-hub/careSetting";
import { pluralize } from "@/lib/copy/pluralize";
import { hasAnyInspection } from "@/lib/facility/inspectionPresence";
import { azDirectedCareLicense } from "@/lib/facility/azDirectedCare";
import {
  citationRecordPhrase,
  emptyWindowSummary,
  facilityPageNoun,
  NO_INSPECTION_DATA_AVAILABLE,
  OLDER_INSPECTIONS_HELD,
  type InspectionRecordsHeld,
} from "@/lib/facility/pageCopy";
import {
  texasRecentResultsSentence,
  texasRecentResultsUnpublished,
  texasRegulatorRecordUrl,
} from "@/lib/facility/texasRecord";
import type { TitleCitationInspection } from "@/lib/facility/titleCitations";
import {
  OR_COUNTS_WITHHELD_LONG,
  OR_COUNTS_WITHHELD_SHORT,
  isOregon,
  orHomeWithholdsCitationClaims,
  orInspectionsMetaDescription,
} from "@/lib/facility/orHold";

/**
 * Clip meta descriptions for `<meta name="description">` and matching OG/Twitter fields.
 * A complete sentence that fits ends on its period. A mid-sentence cut uses a word boundary and an ellipsis. Length stays ≤ `max`.
 * Abbreviations (single capital letter + period, e.g. "St.", "Dr.", "Mt.") are never treated
 * as sentence boundaries, preventing truncation mid-city-name like "…in St.…".
 */
export function clipMetaDescription(text: string, max = 160): string {
  const t = text.trim();
  if (t.length <= max) return t;

  const ellipsis = "…";
  const budget = max - ellipsis.length;
  const slice = t.slice(0, budget);
  const window = t.slice(0, max);
  const preferFrom = Math.floor(max * 0.6);

  // Last real sentence end that fits. A complete sentence keeps its period
  // and does not gain an ellipsis. Skip "St." and "Dr.".
  for (let i = window.length - 1; i >= 0; i--) {
    const c = window[i];
    if (c === "." || c === "!" || c === "?") {
      const next = window[i + 1];
      if (next === undefined || /\s/.test(next ?? "")) {
        const prev = i > 0 ? window[i - 1] : "";
        const prevPrev = i > 1 ? window[i - 2] : "";
        const prevPrevPrev = i > 2 ? window[i - 3] : "";
        // Single uppercase: "N.", "A.", "U.", etc.
        const isSingleUpperAbbrev =
          /[A-Z]/.test(prev) && (prevPrev === "" || /[\s\-]/.test(prevPrev));
        // Two-letter uppercase-initial: "St.", "Dr.", "Mt.", "Rd.", "Jr.", "Sr.", etc.
        const isTwoLetterAbbrev =
          /[a-z]/.test(prev) &&
          /[A-Z]/.test(prevPrev) &&
          (prevPrevPrev === "" || /[\s\-]/.test(prevPrevPrev));
        const isAbbreviation = isSingleUpperAbbrev || isTwoLetterAbbrev;
        if (isAbbreviation) continue;
        const out = window.slice(0, i + 1).trim();
        // A complete sentence that fits ends on its period. The ellipsis is
        // only for a cut that lands in the middle of a sentence.
        if (out.length > 0 && out.length <= max) return out;
      }
    }
  }

  const lastSpace = slice.lastIndexOf(" ");
  if (lastSpace > preferFrom && lastSpace > 0) {
    return slice.slice(0, lastSpace).trim() + ellipsis;
  }

  return slice.trim() + ellipsis;
}

/**
 * State regulator abbreviation used inline in meta/prose copy ("CDSS citations",
 * "MDH citations", etc.). Mirrors `regulatorLicensePageLabel` but as a bare
 * abbreviation suitable for prose.
 */
export const REGULATOR_ABBR: Record<string, string> = {
  CA: "CDSS",
  TX: "HHSC",
  OR: "OR DHS",
  WA: "DSHS",
  MN: "MDH",
  UT: "DLBC",
  IL: "IDPH",
  PA: "PA DHS",
  AZ: "ADHS",
  MO: "DHSS",
  CO: "CDPHE",
};

/**
 * Format an ISO date (e.g. "2025-07-14") as "Jul 2025". Returns null when input
 * is missing so callers can drop the fragment cleanly.
 */
export function shortMonthYear(iso: string | null | undefined): string | null {
  if (!iso) return null;
  const d = new Date(`${iso}T12:00:00`);
  if (Number.isNaN(d.getTime())) return null;
  return d.toLocaleString("en-US", {
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
}

const STATE_ABBR: Record<string, string> = {
  California: "CA",
  Washington: "WA",
  Oregon: "OR",
  Minnesota: "MN",
  Texas: "TX",
  Pennsylvania: "PA",
  Utah: "UT",
  Illinois: "IL",
  Arizona: "AZ",
  Missouri: "MO",
  Colorado: "CO",
};

const MAX_TITLE = 70;

/** Clip a title string to MAX_TITLE characters at a word boundary. */
function clipTitle(s: string): string {
  if (s.length <= MAX_TITLE) return s;
  const cut = s.slice(0, MAX_TITLE);
  const lastSpace = cut.lastIndexOf(" ");
  return (lastSpace > MAX_TITLE * 0.6 ? cut.slice(0, lastSpace) : cut).trimEnd() + "…";
}


function stripMemoryCareWords(text: string): string {
  return text
    .replace(/\bmemory care\b/gi, " ")
    .replace(/\s{2,}/g, " ")
    .replace(/^[\s,./-]+|[\s,./-]+$/g, "")
    .trim();
}

/**
 * Prose for the no-inspection title. The short form is the chip already
 * shown on city lists. Neither form adds the words "Memory Care".
 */
function licenseTitlePhrase(label: string | null | undefined): { prose: string; short: string } {
  const raw = stripMemoryCareWords(label ?? "");
  const known: Record<string, { prose: string; short: string }> = {
    AL: { prose: "Assisted Living", short: "AL" },
    ALF: { prose: "Assisted Living", short: "ALF" },
    "ALF**": { prose: "Assisted Living", short: "ALF" },
    "ASSISTED LIVING": { prose: "Assisted Living", short: "AL" },
    "TYPE A": { prose: "Assisted Living", short: "AL" },
    "TYPE B": { prose: "Assisted Living", short: "AL" },
    "TYPE C": { prose: "Assisted Living", short: "AL" },
    "ASSISTED LIVING (NO DEMENTIA CARE LICENSE)": { prose: "Assisted Living", short: "AL" },
    RCF: { prose: "Residential Care Facility", short: "RCF" },
    "RESIDENTIAL CARE": { prose: "Residential Care Facility", short: "RCF" },
    RCFE: { prose: "Residential Care Facility for the Elderly", short: "RCFE" },
    "RCFE-CCRC": { prose: "Residential Care Facility for the Elderly", short: "RCFE" },
    "PERSONAL CARE": { prose: "Personal Care", short: "Personal Care" },
    NF: { prose: "Nursing Home", short: "NF" },
    SNF: { prose: "Nursing Home", short: "SNF" },
    "NURSING HOME": { prose: "Nursing Home", short: "Nursing Home" },
    ALDC: { prose: "Assisted Living with Dementia Care", short: "ALDC" },
    CCRC: { prose: "Continuing Care", short: "CCRC" },
    "ALF/RCF": { prose: "Assisted Living or Residential Care", short: "ALF/RCF" },
    "CARE FACILITY": { prose: "Care Facility", short: "Care Facility" },
  };
  const hit = known[raw.toUpperCase()];
  if (hit) return hit;
  if (!raw) return { prose: "Care Facility", short: "Care Facility" };
  return { prose: raw, short: raw };
}

function finiteCitationTotal(
  rows: readonly { count: number }[] | null | undefined,
): number | null {
  if (!rows) return null;
  let total = 0;
  for (const row of rows) {
    if (!Number.isFinite(row.count)) return null;
    total += row.count;
  }
  return total;
}

/** Every citation is on the one inspection whose date the title names. */
function citationsMatchNamedInspection(
  citationCount: number,
  lastInspectionDate: string | null | undefined,
  rows: readonly TitleCitationInspection[] | null | undefined,
): boolean {
  if (citationCount <= 0 || !lastInspectionDate || !rows) return false;
  if (finiteCitationTotal(rows) !== citationCount) return false;
  const named = lastInspectionDate.slice(0, 10);
  const positive = rows.filter((row) => row.count > 0);
  return positive.length === 1 && positive[0]!.date.slice(0, 10) === named;
}

/** Every citation falls in the calendar year the title names. */
function citationsMatchNamedYear(
  citationCount: number,
  lastInspectionDate: string | null | undefined,
  byYear: Record<number, number> | null | undefined,
): boolean {
  if (citationCount <= 0 || !lastInspectionDate || !byYear) return false;
  const year = Number(lastInspectionDate.slice(0, 4));
  if (!Number.isFinite(year)) return false;
  const total = finiteCitationTotal(Object.values(byYear).map((count) => ({ count })));
  if (total !== citationCount) return false;
  return (byYear[year] ?? 0) === citationCount;
}

function stateRecordsTitle(name: string, stateName: string): string {
  const abbr = STATE_ABBR[stateName] ?? stateName;
  return `${name}, ${abbr} | State inspection records`;
}

function licenseFallbackTitles(place: string, licenseLabel: string | null | undefined): string[] {
  const { prose, short } = licenseTitlePhrase(licenseLabel);
  const titles = [`${place} — Licensed ${prose}`];
  if (short !== prose) titles.push(`${place} — Licensed ${short}`);
  titles.push(`${place} — ${short}`);
  return titles;
}

/**
 * Name and city first so facility-name searches match the SERP, then a
 * concrete hook (citation count and last inspection date) so the result
 * looks like the home's page, not a generic reports dump.
 *
 * GSC (28 days ending 2026-11-24): name queries at ~position 11 with 0
 * clicks ("fields of florissant", "st peters post acute"). The
 * "{Name}, {City}: Inspection Record & Citations ({Year})" title tied the
 * profile to its /inspections subpage. Year is the last inspection year
 * we hold — never the generate date. The description states the citation
 * count and, when both numbers exist, weighted citations per bed.
 */
export function buildFacilityTitle(input: {
  name: string;
  stateName: string;
  city: string;
  citationCount?: number | null;
  inspectionCount?: number | null;
  reviewCount?: number | null;
  /**
   * Countable citations on each inspection in the same 3-year window as
   * `citationCount`. The title names a citation total only when these rows
   * show that every citation is on the inspection, or in the year, it names.
   */
  citationsByInspection?: readonly TitleCitationInspection[] | null;
  /** Same citations, summed by calendar year. Not inferred from the total. */
  citationsByYear?: Record<number, number> | null;
  /** ISO yyyy-mm-dd of the latest inspection, used for the title year. */
  lastInspectionDate?: string | null;
  /** When Washington and not memory care, use the Adult Family Home / Assisted Living suffix. */
  stateCode?: string;
  waFacilityType?: string | null;
  dementiaTier?: "memory-care" | "confirmed-accepts" | "credential" | "neither";
  /**
   * License chip from listLicenseLabel. Used when there is no inspection,
   * including an Arizona home that is not licensed for Directed Care.
   */
  licenseLabel?: string | null;
  /** ADHS care level. Directed Care is the no-inspection Arizona title only when this says so. */
  azLicenseLevel?: string | null;
}): string {
  const { name, stateName, city, citationCount, inspectionCount, reviewCount, lastInspectionDate } = input;
  const abbr = STATE_ABBR[stateName] ?? stateName;
  const place = `${name}, ${city}`;
  const placeAbbr = `${name}, ${city}, ${abbr}`;
  const inspections = inspectionCount ?? 0;
  const reviews = reviewCount ?? 0;
  const year = lastInspectionDate?.slice(0, 4) ?? null;
  const inspected = shortMonthYear(lastInspectionDate);
  // A zero total is not a title claim. Texas still drops the hook and keeps
  // the inspection-record candidates below. Other states use the records title.
  if (
    inspections > 0 &&
    (isOregon(input.stateCode) || (citationCount === 0 && input.stateCode !== "TX"))
  ) {
    return clipTitle(stateRecordsTitle(name, stateName));
  }
  const inspectionHook = citationsMatchNamedInspection(
    citationCount ?? 0,
    lastInspectionDate,
    input.citationsByInspection,
  );
  const yearHook = citationsMatchNamedYear(
    citationCount ?? 0,
    lastInspectionDate,
    input.citationsByYear,
  );
  if (inspections > 0 && (citationCount ?? 0) > 0 && !inspectionHook && !yearHook) {
    return clipTitle(stateRecordsTitle(name, stateName));
  }
  const citationHook =
    inspections > 0 &&
    citationCount != null &&
    citationCount > 0 &&
    !(input.stateCode === "TX" && citationCount === 0) &&
    (inspectionHook || yearHook)
      ? pluralize(citationCount, "citation", "citations")
      : null;
  const facts: string[] = [];
  if (inspections > 0) facts.push(pluralize(inspections, "inspection", "inspections"));
  if (
    citationCount != null &&
    citationCount > 0 &&
    inspections > 0 &&
    !(input.stateCode === "TX" && citationCount === 0)
  ) {
    facts.push(pluralize(citationCount, "citation", "citations"));
  }
  if (reviews > 0) facts.push("reviews");

  const waNotMemoryCare =
    (input.stateCode === "WA" || input.stateName === "Washington") &&
    input.dementiaTier != null &&
    input.dementiaTier !== "memory-care";
  const waKind =
    (input.waFacilityType ?? "").trim().toUpperCase() === "AFH"
      ? "Adult Family Home"
      : "Assisted Living";
  const waWithAccepts =
    input.dementiaTier === "confirmed-accepts"
      ? `${waKind}, Accepts Dementia`
      : input.dementiaTier === "credential"
        ? `${waKind}, Dementia Credential`
        : waKind;
  const azDirected =
    (input.stateCode === "AZ" || input.stateName === "Arizona") &&
    azDirectedCareLicense(input.azLicenseLevel);
  const inspectionTitles =
    inspections > 0
      ? [
          inspectionHook && citationHook && inspected
            ? `${place} — ${citationHook}, inspected ${inspected}`
            : null,
          yearHook && citationHook ? `${place} — ${citationHook}${year ? ` (${year})` : ""}` : null,
          inspected ? `${place} — last inspected ${inspected}` : null,
          year ? `${place}: Inspection record (${year})` : `${place}: Inspection record`,
          `${placeAbbr}: Inspection record`,
        ].filter((candidate): candidate is string => candidate != null)
      : azDirected
        ? [`${place}: Directed Care Home`, `${placeAbbr}: Directed Care Home`]
        : waNotMemoryCare
          ? [`${place}: ${waWithAccepts}`, `${place}: ${waKind}`, `${placeAbbr}: ${waKind}`]
          : licenseFallbackTitles(place, input.licenseLabel);
  const candidates = [
    ...inspectionTitles,
    facts.length ? `${place}: ${joinTitleFacts(facts)}` : placeAbbr,
    facts.length > 1 ? `${place}: ${joinTitleFacts(facts.slice(0, -1))}` : place,
    placeAbbr,
    `${name}, ${city}`,
    `${name}, ${abbr}`,
    name,
  ];
  return clipTitle(candidates.find((candidate) => candidate.length <= MAX_TITLE) ?? name);
}

/**
 * Title for /{state}/memory-care. The state hub held this title while it was
 * the memory care page; the hub now lists every licensed home.
 */
export function buildStateMemoryCareTitle(stateName: string, regulatorAbbr: string): string {
  const candidates = [
    `${stateName} Memory Care Licensing Inspection Reports | ${regulatorAbbr}`,
    `${stateName} Memory Care Inspection Reports | ${regulatorAbbr} Lookup`,
    `Memory Care Inspection Reports in ${stateName}`,
    `Memory Care in ${stateName} - Inspection Data`,
  ];
  return clipTitle(candidates.find((candidate) => candidate.length <= MAX_TITLE) ?? candidates[candidates.length - 1]!);
}

/**
 * State hub title that answers regulator-lookup queries. The hub lists every
 * licensed home, so the default title says care homes. `allHomesMemoryCare`
 * keeps the memory care title only where every published home is labeled
 * (Illinois, Texas today).
 */
export function buildStateHubTitle(
  stateName: string,
  regulatorAbbr: string,
  stateCode?: string,
  allHomesMemoryCare = false,
): string {
  const setting = stateCode ? careSettingCopy(stateCode) : null;
  const topic = setting?.h1Topic ?? "Licensed homes";
  const candidates =
    stateCode === "AZ"
      ? [
          `${stateName} Directed Care Licensing Inspection Reports | ${regulatorAbbr}`,
          `${stateName} Directed Care Inspection Reports | ${regulatorAbbr} Lookup`,
          `Directed Care Inspection Reports in ${stateName}`,
          `Directed Care in ${stateName} - Inspection Data`,
        ]
      : stateCode === "WA"
        ? [
            `${stateName} Dementia Care Licensing Inspection Reports | ${regulatorAbbr}`,
            `${stateName} Dementia Care Inspection Reports | ${regulatorAbbr} Lookup`,
            `Dementia Care Inspection Reports in ${stateName}`,
            `Dementia Care in ${stateName} - Inspection Data`,
          ]
        : stateCode === "PA"
          ? [
              `${stateName} Personal Care Home License Search | ${regulatorAbbr}`,
              `${stateName} Assisted Living License Search | ${regulatorAbbr}`,
              `${stateName} Personal Care Licensing Inspection Reports | ${regulatorAbbr}`,
              `${stateName} Personal Care Inspection Reports | ${regulatorAbbr} Lookup`,
              `Personal Care Inspection Reports in ${stateName}`,
              `${topic} in ${stateName} - Inspection Data`,
            ]
          : allHomesMemoryCare
            ? [
                `${stateName} Memory Care Licensing Inspection Reports | ${regulatorAbbr}`,
                `${stateName} Memory Care Inspection Reports | ${regulatorAbbr} Lookup`,
                `Memory Care Inspection Reports in ${stateName}`,
                `Memory Care in ${stateName} - Inspection Data`,
              ]
            : [
                `${stateName} Licensing Inspection Reports | ${regulatorAbbr} Lookup`,
                `${stateName} State Licensing Inspection Records | ${regulatorAbbr}`,
                `Licensing Inspection Reports in ${stateName}`,
                `Licensed Care Homes in ${stateName} - Inspection Data`,
              ];
  return clipTitle(candidates.find((candidate) => candidate.length <= MAX_TITLE) ?? candidates[candidates.length - 1]!);
}

/**
 * State-hub meta description when the state has at least one listed home.
 * Returns null at a zero count so the page can use its static fallback.
 * No "refreshed" date: the hub's lastRefreshed value is the newest facility
 * row's updated_at, not a date on the state's record.
 */
export function buildStateHubDescription(input: {
  stateCode: string;
  stateName: string;
  regulatorAbbr: string;
  facilityCount: number;
  severeCount: number;
  /**
   * Oregon pages pass this while citation claims are withheld. The default
   * stays the severe-count sentence so existing callers are unchanged.
   */
  omitSevereCount?: boolean;
  /** Nursing homes inside `facilityCount`. Named apart from the state's own license types. */
  nursingHomeCount?: number;
  /** True when part of the severe count is from CMS surveys. */
  cmsRecords?: boolean;
}): string | null {
  const { stateCode, stateName, regulatorAbbr, facilityCount, severeCount } = input;
  if (facilityCount <= 0) return null;
  const source = input.cmsRecords ? `${regulatorAbbr}, CMS` : regulatorAbbr;
  const severe = `${pluralize(severeCount, "severe deficiency", "severe deficiencies")} in the last 24 months (${source}).`;
  const nursingHomes = Math.min(input.nursingHomeCount ?? 0, facilityCount);
  /** ": 357 personal care and assisted living, 589 nursing homes", or nothing when there are none. */
  const split = (otherType: string) =>
    nursingHomes > 0
      ? `: ${facilityCount - nursingHomes} ${otherType}, ${pluralize(nursingHomes, "nursing home")}`
      : "";
  const independent = ` Independent ${regulatorAbbr} data.`;
  if (stateCode === "CO") {
    return `${pluralize(facilityCount, "licensed home")} across Colorado. Assisted living records are from CDPHE. Nursing homes are from CMS. The two are not ranked together.`;
  }
  if (stateCode === "AZ") {
    return `${pluralize(facilityCount, "licensed assisted living home")} across ${stateName}, with Directed Care licenses labeled. ${severe}${independent}`;
  }
  if (stateCode === "WA") {
    return `${pluralize(facilityCount, "licensed home")} across ${stateName}${split("assisted living and adult family homes")}. ${severe}${independent}`;
  }
  if (stateCode === "PA") {
    return `Pennsylvania personal care home license search and inspection records. ${pluralize(facilityCount, "licensed home")} on file${split("personal care and assisted living")}. Official lookup is the DHS provider directory; we publish the inspection record.${independent}`;
  }
  if (input.omitSevereCount) {
    return `${pluralize(facilityCount, "licensed care home")} across ${stateName}. ${OR_COUNTS_WITHHELD_LONG}${independent}`;
  }
  return `${pluralize(facilityCount, "licensed care home")} across ${stateName}. ${severe}${independent}`;
}

/**
 * Title of a home's full-report page. Must not look like the profile title
 * (name + city + citation hook) so name queries stay on the profile.
 */
export function buildFacilityReportsTitle(input: {
  name: string;
  stateName: string;
  city: string;
}): string {
  const { name, stateName, city } = input;
  const abbr = STATE_ABBR[stateName] ?? stateName;
  const candidates = [
    `${name}, ${city}: Full ${abbr} inspection reports`,
    `${name}, ${city}: Full inspection reports`,
    `${name}: Full inspection reports`,
    `${name}: Inspection reports`,
    name,
  ];
  return clipTitle(candidates.find((candidate) => candidate.length <= MAX_TITLE) ?? name);
}

function joinTitleFacts(facts: string[]): string {
  if (facts.length <= 1) return facts[0] ?? "";
  if (facts.length === 2) return `${facts[0]} and ${facts[1]}`;
  return `${facts.slice(0, -1).join(", ")} and ${facts[facts.length - 1]}`;
}

/** One factual sentence for the top of a facility page. Null when there is no record to cite. */
export function buildFacilityRecordSentence(input: {
  citationCount: number;
  inspectionCount: number;
  lastInspected: string | null;
  regulatorAbbr: string;
  licenseNumber: string | null;
  stateCode?: string | null;
  /** Deficiency rows we hold, any year. `0` is an empty file, not an unknown one. */
  heldCount?: number | null;
  olderCitation?: boolean;
  /** ISO date of the newest deficiency row, any year. */
  lastCitationDate?: string | null;
  /** ISO date of the oldest inspection we hold. */
  earliestInspectionDate?: string | null;
  /** Inspection rows ever. Zero is an empty file, not a clean record. */
  inspectionRows?: number | null;
  /** Non-Texas. "older" names an empty window whose visits are all older. */
  recordsHeld?: InspectionRecordsHeld | null;
}): string | null {
  if (input.inspectionRows != null && !hasAnyInspection(input.inspectionRows)) return `${NO_INSPECTION_DATA_AVAILABLE}.`;
  if (
    input.stateCode &&
    texasRecentResultsUnpublished(input.stateCode, input.inspectionCount, input.citationCount)
  ) {
    return texasRecentResultsSentence(texasRegulatorRecordUrl());
  }
  if (input.recordsHeld === "older" && input.inspectionCount < 1) {
    const line = emptyWindowSummary(input.lastInspected, input.stateCode);
    return input.licenseNumber ? `${line} License ${input.licenseNumber}.` : line;
  }
  if (input.inspectionCount < 1) {
    return input.licenseNumber
      ? `No ${input.regulatorAbbr} inspection is in the records we hold. License ${input.licenseNumber}.`
      : null;
  }
  const cite = orHomeWithholdsCitationClaims({ state: input.stateCode })
    ? OR_COUNTS_WITHHELD_SHORT.replace(/\.$/, "")
    : citationRecordPhrase({
        stateCode: input.stateCode,
        regulatorAbbr: input.regulatorAbbr,
        windowCount: input.citationCount,
        inspectionCount: input.inspectionCount,
        heldCount: input.heldCount,
        olderCitation: input.olderCitation,
        lastCitationDate: input.lastCitationDate,
        earliestInspectionDate: input.earliestInspectionDate,
      });
  const parts = [cite];
  if (input.lastInspected) parts.push(`last inspected ${input.lastInspected}`);
  if (input.licenseNumber) parts.push(`license ${input.licenseNumber}`);
  return `${parts.join(", ")}.`;
}

/** Minimum length for meta descriptions to avoid Ahrefs/Google "too short" warnings. */
const MIN_DESC = 110;

/**
 * Meta description for a facility SERP result. Citation text names the window
 * or the records we hold. A peer sentence is the measured value against the
 * peer median, and only when both numbers are present.
 */
/**
 * States whose stored citation text is the inspector's own finding. Elsewhere
 * the text is the rule cited (CO, MO, IL) or our summary of a PDF (WA), so the
 * description must not promise the inspector's words (2026-12-16 audit).
 */
const INSPECTOR_WORDS_STATES = new Set(["CA", "AZ", "MN", "OR", "PA", "UT"]);

/** Visits in these files carry no link to a report the reader can open. */
const NO_REPORT_LINK_STATES = new Set(["CO", "IL"]);

/**
 * What the reports page prints for each citation. The page intro and its meta
 * description share this, so neither can promise text the page does not have.
 * A nursing home's rows are CMS tag statements in every state but Oregon,
 * where the state's own file covers them.
 */
export function inspectionTextPhrase(stateCode: string | null | undefined, nursingHome = false): string {
  const code = (stateCode ?? "").toUpperCase();
  if (nursingHome && code !== "OR") return "with the federal rule cited";
  if (INSPECTOR_WORDS_STATES.has(code)) return "in the inspector's words";
  if (code === "WA") return "summarized from the state's reports, with links to the originals";
  if (NO_REPORT_LINK_STATES.has(code)) return "with the rule cited";
  return "with the rule cited and a link to the state's report";
}

/** Inspections-page description. Non-Oregon wording is the previous sentence. */
export function buildFacilityInspectionsDescription(input: {
  name: string;
  city: string;
  stateName: string;
  agencyShort: string;
  stateCode: string | null;
  nursingHome?: boolean;
}): string {
  if (orHomeWithholdsCitationClaims({ state: input.stateCode })) {
    return orInspectionsMetaDescription(input.name, input.city, input.stateName);
  }
  const wording = inspectionTextPhrase(input.stateCode, input.nursingHome);
  return `Full ${input.agencyShort} inspection reports for ${input.name} in ${input.city} — every citation in the last three years, ${wording}. For the home's summary, costs, and nearby comparisons, open the profile.`;
}

export function buildFacilityDescription(f: {
  name: string;
  stateName: string;
  stateCode?: string;
  city: string;
  citationCount: number;
  inspectionCount?: number;
  reviewCount?: number;
  /** Regulator abbreviation: "CDSS" / "DSHS" / "OR DHS" / "MDH" */
  agency: string;
  /** Pre-formatted month+year string, e.g. "Apr 2026" */
  lastInspected: string | null;
  heldCount?: number | null;
  olderCitation?: boolean;
  lastCitationDate?: string | null;
  earliestInspectionDate?: string | null;
  basisRecorded?: boolean;
  nursingHome?: boolean;
  /** Stored license type. Utah uses it so a secure-bed basis does not name memory care. */
  licenseType?: string | null;
  /** Non-Texas. When "older", an empty window is not "no inspection in the records we hold". */
  recordsHeld?: InspectionRecordsHeld | null;
  severityValue?: number | null;
  severityPeerMedian?: number | null;
  windowMonths?: number | null;
  /** Draft view only. When set, this replaces the stored-snapshot peer sentence. */
  peerSentence?: string | null;
  /** Inspection rows ever. Zero omits the peer sentence and any citation count. */
  inspectionRows?: number | null;
  /** False when the state does not publish bed counts. Peer copy then omits "similar-size". */
  bedsKnown?: boolean;
}): string {
  if (f.inspectionRows != null && !hasAnyInspection(f.inspectionRows)) {
    const sentence = `${f.name} in ${f.city}, ${f.stateName}. ${NO_INSPECTION_DATA_AVAILABLE}.`;
    const full = `${sentence} View the home on StarlynnCare.`;
    return full.length >= MIN_DESC
      ? full
      : `${sentence} This is a licensed home in ${f.city}, ${f.stateName}. View the home on StarlynnCare.`;
  }
  const inspectionCount = f.inspectionCount ?? 0;
  const olderWindow = f.recordsHeld === "older" && inspectionCount < 1;
  if (orHomeWithholdsCitationClaims({ state: f.stateCode }) && (inspectionCount >= 1 || olderWindow)) {
    const noun = facilityPageNoun({
      stateCode: f.stateCode ?? "",
      basisRecorded: f.nursingHome ? false : f.basisRecorded === true,
      nursingHome: f.nursingHome,
      licenseType: f.licenseType,
    });
    const inspected = f.lastInspected ? ` Last inspected ${f.lastInspected}.` : "";
    const lead = `${f.name} in ${f.city}, ${f.stateName} is a ${noun}.${inspected} ${OR_COUNTS_WITHHELD_SHORT}`;
    if (lead.length >= MIN_DESC) return lead;
    return `${lead} View the full inspection record on StarlynnCare.`;
  }
  const unpublishedTexas =
    f.stateCode != null &&
    texasRecentResultsUnpublished(f.stateCode, inspectionCount, f.citationCount);
  // Every visit we hold is older than the window: say so, and name the last
  // visit once, instead of "no inspection is in the records we hold".
  const olderOnly = f.recordsHeld === "older" && inspectionCount < 1 && !unpublishedTexas;
  const citations = orHomeWithholdsCitationClaims({ state: f.stateCode }) && inspectionCount >= 1
    ? OR_COUNTS_WITHHELD_LONG.replace(/\.$/, "")
    : olderOnly
    ? emptyWindowSummary(f.lastInspected, f.stateCode).replace(/\.$/, "")
    : inspectionCount < 1 && !unpublishedTexas
      ? `No ${f.agency} inspection is in the records we hold`
      : citationRecordPhrase({
          stateCode: f.stateCode,
          regulatorAbbr: f.agency,
          windowCount: f.citationCount,
          inspectionCount,
          heldCount: f.heldCount,
          // The snippet uses the window count only. "Last citation <date>"
          // belongs on the profile body; appending it here repeats the date
          // next to "last inspected".
          earliestInspectionDate: f.earliestInspectionDate,
        });
  const inspPart = !olderOnly && f.lastInspected ? ` · last inspected ${f.lastInspected}` : "";
  const ctaSuffix = `View the full inspection record on StarlynnCare.`;
  const reviewCta =
    (f.reviewCount ?? 0) > 0
      ? ` Read reviews and the full ${f.agency} inspection record on StarlynnCare.`
      : ` Read the full ${f.agency} inspection record on StarlynnCare.`;
  const padNoun = facilityPageNoun({
    stateCode: f.stateCode ?? "",
    basisRecorded: f.nursingHome ? false : f.basisRecorded === true,
    nursingHome: f.nursingHome,
    licenseType: f.licenseType,
  });

  // Lead with the record, not the comparison. The peer figure stays on the page.
  const inspected = !olderOnly && f.lastInspected ? `, last inspected ${f.lastInspected}` : "";
  const agencyBit = !olderOnly && f.lastInspected ? ` (${f.agency})` : "";
  const recordLead = `${citations}${inspected}${agencyBit}.`;
  const full = `${recordLead} ${ctaSuffix}`;
  if (full.length >= MIN_DESC) return full;
  const padded = `${recordLead} ${padNoun} in ${f.city}, ${f.stateName}. ${ctaSuffix}`;
  if (padded.length >= MIN_DESC) return padded;
  const named = `${f.name} in ${f.city}, ${f.stateName} · ${citations}${inspPart}.`;
  const core = named + reviewCta;
  if (core.length >= MIN_DESC) return core;
  return `${named} ${padNoun.charAt(0).toUpperCase()}${padNoun.slice(1)}. ${ctaSuffix}`;
}

export type FacilitySnippetVariant = "meta" | "prose";

export interface FacilitySnippetArgs {
  facilityName: string;
  stateName: string;
  stateCode: string;
  /** Composite percentile 0–100, higher = better. Kept for callers; not printed. */
  percentile: number | null;
  /** Sub-metric percentiles — used to surface the worst signal instead of the composite. */
  severityPercentile?: number | null;
  frequencyPercentile?: number | null;
  repeatsPercentile?: number | null;
  /** Deficiency rows inside the 3-year window. */
  citationCount: number;
  /** Inspections in the profile window. Used so Texas does not call an empty window clean. */
  inspectionCount?: number;
  /** Most recent inspection date as ISO yyyy-mm-dd. */
  lastInspectionDate: string | null;
  /** Pre-formatted last-inspected label. When set, used instead of shortMonthYear. */
  lastInspected?: string | null;
  /** "meta" emits a compact line. "prose" emits a sentence for the page. Default "meta". */
  variant?: FacilitySnippetVariant;
  /** Overrides the state-level regulator abbreviation. Colorado nursing homes are CMS, not CDPHE. */
  regulatorAbbr?: string | null;
  heldCount?: number | null;
  olderCitation?: boolean;
  lastCitationDate?: string | null;
  earliestInspectionDate?: string | null;
  /** Weighted citations per bed. Omitted from the sentence when null. */
  severityValue?: number | null;
  severityPeerMedian?: number | null;
  windowMonths?: number | null;
  /** Draft view only. When set, this replaces the stored-snapshot peer sentence. */
  peerSentence?: string | null;
  /** Inspection rows ever. Zero omits the peer sentence and any citation count. */
  inspectionRows?: number | null;
}

/**
 * Citation sentence for the lede and the JSON-LD description. The peer clause
 * is the measured value against the peer median. It is omitted when either
 * number is missing.
 */
export function buildFacilitySnippet(args: FacilitySnippetArgs): string {
  const {
    facilityName,
    stateCode,
    citationCount,
    lastInspectionDate,
    variant = "meta",
    regulatorAbbr,
  } = args;

  if (args.inspectionRows != null && !hasAnyInspection(args.inspectionRows)) return `${NO_INSPECTION_DATA_AVAILABLE}.`;
  const reg = regulatorAbbr?.trim() || REGULATOR_ABBR[stateCode] || "state";
  const citeFrag = citationRecordPhrase({
    stateCode,
    regulatorAbbr: reg,
    windowCount: citationCount,
    inspectionCount: args.inspectionCount ?? 1,
    heldCount: args.heldCount,
    olderCitation: args.olderCitation,
    lastCitationDate: args.lastCitationDate,
    earliestInspectionDate: args.earliestInspectionDate,
  });

  const inspMo = args.lastInspected ?? shortMonthYear(lastInspectionDate);
  const inspFrag = inspMo ? `last inspected ${inspMo}` : null;
  if (orHomeWithholdsCitationClaims({ state: stateCode })) {
    const note = OR_COUNTS_WITHHELD_SHORT.replace(/\.$/, "");
    if (variant === "prose") {
      return `${facilityName}: ${note}${inspFrag ? `; ${inspFrag}` : ""}.`;
    }
    return `${note}${inspFrag ? ` · ${inspFrag}` : ""}. Independent public-record review on StarlynnCare.`;
  }
  if (variant === "prose") {
    const lead =
      orHomeWithholdsCitationClaims({ state: stateCode }) || citeFrag.includes("records we hold")
        ? `${facilityName}: ${citeFrag}`
        : `${facilityName} has ${citeFrag}`;
    return `${lead}${inspFrag ? `; ${inspFrag}` : ""}.`;
  }

  return `${citeFrag}${inspFrag ? ` · ${inspFrag}` : ""}. Independent public-record review on StarlynnCare.`;
}

function wordCount(text: string): number {
  return text.trim().split(/\s+/).filter(Boolean).length;
}

/**
 * 40–60 word above-the-fold answer for facility-name and inspection queries.
 * Returns null when the record is too thin to support a paragraph without padding.
 */
export function buildFacilityDirectAnswer(input: {
  name: string;
  city: string;
  stateName: string;
  stateCode?: string;
  regulatorAbbr: string;
  licenseNumber: string | null;
  inspectionCount: number;
  citationCount: number;
  lastInspected: string | null;
  beds: number | null;
  /** Override the "is a … home" noun. */
  facilityNoun?: string;
  /** When set and not Directed Care, the Arizona sentence does not use that license level. */
  azLicenseLevel?: string | null;
  /** When set, a memory-care license noun is used only if this is true. */
  basisRecorded?: boolean;
  /** Stored license type. Utah uses it so a secure-bed basis does not name memory care. */
  licenseType?: string | null;
  heldCount?: number | null;
  olderCitation?: boolean;
  lastCitationDate?: string | null;
  earliestInspectionDate?: string | null;
  /** Inspection rows ever. Zero replaces the window-empty sentence. */
  inspectionRows?: number | null;
  /** Non-Texas. "older" replaces "on file yet" when every visit is older than the window. */
  recordsHeld?: InspectionRecordsHeld | null;
}): string | null {
  if (input.inspectionCount < 1 && !input.licenseNumber && input.inspectionRows !== 0) return null;

  const license = input.licenseNumber ? ` License ${input.licenseNumber}.` : "";
  const beds = input.beds != null ? ` Licensed for ${input.beds} beds.` : "";
  const inspected = input.lastInspected ? ` Last inspected ${input.lastInspected}.` : "";
  const citeKnown =
    input.heldCount != null ||
    input.olderCitation != null ||
    input.lastCitationDate != null ||
    input.earliestInspectionDate != null;

  let record: string;
  if (input.inspectionRows != null && !hasAnyInspection(input.inspectionRows)) {
    record = `${NO_INSPECTION_DATA_AVAILABLE}.`;
  } else if (
    input.stateCode &&
    texasRecentResultsUnpublished(input.stateCode, input.inspectionCount, input.citationCount)
  ) {
    record = texasRecentResultsSentence(texasRegulatorRecordUrl());
  } else if (input.recordsHeld === "older" && input.inspectionCount < 1) {
    record = OLDER_INSPECTIONS_HELD;
  } else if (input.inspectionCount < 1) {
    record = `No ${input.regulatorAbbr} inspection is on file yet.`;
  } else if (orHomeWithholdsCitationClaims({ state: input.stateCode }) && input.inspectionCount >= 1) {
    record = OR_COUNTS_WITHHELD_LONG;
  } else if (input.stateCode === "TX" && input.citationCount === 0) {
    record = "HHSC has not published a citation count for this home in the last 3 years.";
  } else if (citeKnown) {
    const visits = `${input.inspectionCount} ${input.regulatorAbbr} ${input.inspectionCount === 1 ? "inspection is" : "inspections are"} on file from the last 3 years.`;
    const cite = citationRecordPhrase({
      stateCode: input.stateCode,
      regulatorAbbr: input.regulatorAbbr,
      windowCount: input.citationCount,
      inspectionCount: input.inspectionCount,
      heldCount: input.heldCount,
      olderCitation: input.olderCitation,
      lastCitationDate: input.lastCitationDate,
      earliestInspectionDate: input.earliestInspectionDate,
    });
    record = `${visits} ${cite}.`;
  } else if (input.citationCount === 0) {
    record = `${input.inspectionCount} ${input.regulatorAbbr} ${input.inspectionCount === 1 ? "inspection is" : "inspections are"} on file from the last 3 years, with no citations in that window.`;
  } else {
    record = `${input.inspectionCount} ${input.regulatorAbbr} ${input.inspectionCount === 1 ? "inspection" : "inspections"} and ${input.citationCount} ${input.citationCount === 1 ? "citation" : "citations"} are on file from the last 3 years.`;
  }

  const arizona = input.stateCode === "AZ" || input.stateName === "Arizona";
  const legacyNoun =
    arizona && azDirectedCareLicense(input.azLicenseLevel)
      ? "Directed Care licensed home"
      : "licensed home";
  const noun =
    input.facilityNoun ??
    (input.basisRecorded == null
      ? legacyNoun
      : facilityPageNoun({
          stateCode: input.stateCode ?? "",
          basisRecorded: input.basisRecorded,
          licenseType: input.licenseType,
        }));

  if (input.inspectionRows != null && !hasAnyInspection(input.inspectionRows)) {
    const empty = `${input.name} is a ${noun} in ${input.city}, ${input.stateName}.${license}${beds} ${record}`;
    return wordCount(empty) < 40 ? `${empty} The license record is on this page.` : empty;
  }

  const base = `${input.name} is a ${noun} in ${input.city}, ${input.stateName}.${license}${beds} ${record}${inspected} Read the dated inspection record on this page.`;
  const words = wordCount(base);
  let body = base;
  if (words < 40) {
    const padded = `${base} Compare it with nearby homes using the same ${input.regulatorAbbr} source.`;
    body = wordCount(padded) <= 70 ? padded : base;
  } else if (words > 60) {
    body = `${input.name} is a ${noun} in ${input.city}, ${input.stateName}.${license} ${record}${inspected} The inspection record is on this page.`;
  }
  return body;
}
