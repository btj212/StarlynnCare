/**
 * Static content data for the California repeat citations report.
 *
 * Rerun on December 23, 2026 against every published California home. This
 * replaces the May 11, 2026 study of 484 homes. The query and the state-site
 * checks behind it are in docs/analyses/repeat_citations_dec_2026.md.
 *
 * METHOD:
 *   A home counts once if the state cited it on two dates, no more than
 *   12 months apart, under the same rule number. Citations that share a
 *   complaint number, or repeat the same finding text, count once. So does a
 *   finding the state issued again in a corrected or replacement report.
 *   Visits from January 1, 2022 to December 23, 2026.
 */

export const REPORT_DATES = {
  published: "2026-05-11",
  updated: "2026-12-25",
  updatedLabel: "December 25, 2026",
  windowStart: "January 1, 2022",
  windowEnd: "December 23, 2026",
} as const;

export const REPORT_COUNTS = {
  homes: 5245,
  citedTwice: 656,
  largeHomes: 649,
  largeCitedTwice: 201,
  smallerHomes: 4596,
  smallerCitedTwice: 455,
  /** By the county of each home's address. */
  counties: 22,
  stateCounties: 58,
  /** Median distinct inspection dates per home inside the window. */
  medianVisitsLarge: 17,
  medianVisitsSmall: 5,
  /** The sample was drawn from the first count, before reissued findings came out. */
  sampleDrawnFrom: 660,
  sampleChecked: 60,
  sampleHeld: 60,
  sampleReplacedPair: 2,
  rowsWithoutRule: 2599,
} as const;

/** Share of homes, rounded to a whole percent. */
export function sharePct(part: number, whole: number): number {
  return Math.round((part / whole) * 100);
}

// ─── Rules most often cited twice within 12 months ───────────────────────────

export type RuleRow = {
  rule: string;
  plain: string;
  homes: number;
};

/** A home can appear under more than one rule, so these do not add up to 656. */
export const TOP_RULES: RuleRow[] = [
  { rule: "87303(a)", plain: "Clean, safe and in good repair", homes: 155 },
  { rule: "87309(a)", plain: "Hazardous items kept out of reach", homes: 109 },
  { rule: "87303(e)(2)", plain: "Hot water at a safe temperature", homes: 66 },
  { rule: "87465(a)(4)", plain: "Help with taking medications", homes: 56 },
  { rule: "87411(a)", plain: "Enough qualified staff", homes: 49 },
];

// ─── Four records, each citation opened on the state site ────────────────────

export type CheckedRecord = {
  name: string;
  city: string;
  beds: number;
  href: string;
  rule: string;
  plain: string;
  /** Dates the state cited this rule. Reissued and amended reports are left out. */
  dates: string[];
  note: string;
};

export const RECORD_YEARS = [2022, 2023, 2024, 2025, 2026] as const;

export const CHECKED_RECORDS: CheckedRecord[] = [
  {
    name: "Astoria Park Senior Living",
    city: "Pasadena",
    beds: 220,
    href: "/california/pasadena/astoria-park-senior-living-603566",
    rule: "87465(a)(4)",
    plain: "Help with taking medications",
    dates: [
      "2025-04-29",
      "2025-10-20",
      "2025-11-22",
      "2026-03-26",
      "2026-06-12",
      "2026-06-23",
      "2026-07-02",
      "2026-07-24",
    ],
    note: "On June 23, 2026, an inspector reviewed medications for 10 residents and found discrepancies for 6.",
  },
  {
    name: "Oakland Heights Senior Living",
    city: "Oakland",
    beds: 197,
    href: "/california/oakland/oakland-heights-senior-living-200513",
    rule: "87303(a)",
    plain: "Clean, safe and in good repair",
    dates: [
      "2022-01-06",
      "2022-03-16",
      "2022-06-02",
      "2022-08-30",
      "2023-02-15",
      "2023-02-24",
      "2024-11-08",
      "2026-08-06",
    ],
    note: "The home’s executive director told the state that ownership and management changed on January 10, 2025. Seven of the eight dates came before that. The state’s March 2022 report calls the home Pacifica Senior Living Oakland.",
  },
  {
    name: "Regency Palms Long Beach",
    city: "Long Beach",
    beds: 91,
    href: "/california/long-beach/regency-palms-long-beach-602567",
    rule: "87465(a)(4)",
    plain: "Help with taking medications",
    dates: [
      "2024-10-02",
      "2024-11-18",
      "2025-03-12",
      "2025-05-29",
      "2025-06-18",
      "2025-08-20",
      "2025-10-24",
    ],
    note: "The state replaced its July 10, 2025 report with the August 20 report, so July 10 is not counted.",
  },
  {
    name: "Vista Terrace of Belmont",
    city: "Belmont",
    beds: 68,
    href: "/california/belmont/vista-terrace-of-belmont-601080",
    rule: "87465(a)(4)",
    plain: "Help with taking medications",
    dates: [
      "2025-02-27",
      "2025-04-29",
      "2025-05-06",
      "2025-07-01",
      "2025-08-26",
      "2025-09-16",
    ],
    note: "The state charged a repeat penalty on five of the six dates: $250 four times, then $1,000. The state now lists the home as Cogir of Belmont.",
  },
];

// ─── Coverage ────────────────────────────────────────────────────────────────

export const COVERED_COUNTIES = [
  "Alameda",
  "Contra Costa",
  "El Dorado",
  "Imperial",
  "Los Angeles",
  "Marin",
  "Mendocino",
  "Napa",
  "Orange",
  "Placer",
  "Riverside",
  "Sacramento",
  "San Bernardino",
  "San Diego",
  "San Francisco",
  "San Luis Obispo",
  "San Mateo",
  "Santa Barbara",
  "Santa Clara",
  "Santa Cruz",
  "Ventura",
  "Yolo",
] as const;
