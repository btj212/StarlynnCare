/**
 * CareScout Cost of Care Survey 2025: published medians only.
 *
 * Provider rates collected July through November 2025; released March 2026.
 * "Assisted living" is CareScout's assisted living community category
 * (private one-bedroom), which it calls residential care in California.
 * Values are copied from CareScout's state data tables and its cost-of-care
 * tool (retrieved 2026-12-15). Never edit a number without a new retrieval.
 * MEMORY.md 2026-12-15: cost guides print published medians only.
 */

export const CARESCOUT_2025_SOURCE = "CareScout Cost of Care Survey 2025";
export const CARESCOUT_2025_TOOL_URL = "https://www.carescout.com/cost-of-care";
export const CARESCOUT_2025_TABLES_URL =
  "https://assets.carescout.com/x/8fcb50422f/282102.pdf";
export const CARESCOUT_2025_RETRIEVED = "2026-12-15";

export type CareScoutMedians = {
  /** Assisted living community, private one-bedroom, monthly. */
  assistedLivingMonthly: number | null;
  assistedLivingAnnual: number | null;
  nursingHomeSemiPrivateMonthly: number | null;
  nursingHomePrivateMonthly: number | null;
};

export const NATIONAL_2025: CareScoutMedians = {
  assistedLivingMonthly: 6200,
  assistedLivingAnnual: 74400,
  nursingHomeSemiPrivateMonthly: 9581,
  nursingHomePrivateMonthly: 10798,
};

export const CALIFORNIA_2025: CareScoutMedians & {
  nonMedicalCaregiverHourly: number;
  nursingHomeSemiPrivateAnnual: number;
  nursingHomePrivateAnnual: number;
} = {
  assistedLivingMonthly: 7000,
  assistedLivingAnnual: 84000,
  nursingHomeSemiPrivateMonthly: 12167,
  nursingHomePrivateMonthly: 15178,
  nursingHomeSemiPrivateAnnual: 146000,
  nursingHomePrivateAnnual: 182135,
  nonMedicalCaregiverHourly: 40,
};

export type CareScoutMetro = CareScoutMedians & {
  /** CareScout's metro area name. */
  area: string;
};

/** All California areas CareScout published for 2025, in its order. */
export const CALIFORNIA_METROS_2025: CareScoutMetro[] = [
  { area: "Bakersfield-Delano", assistedLivingMonthly: 6770, assistedLivingAnnual: 81243, nursingHomeSemiPrivateMonthly: 10357, nursingHomePrivateMonthly: 10874 },
  { area: "Chico", assistedLivingMonthly: 5473, assistedLivingAnnual: 65670, nursingHomeSemiPrivateMonthly: 13429, nursingHomePrivateMonthly: null },
  { area: "Fresno", assistedLivingMonthly: 6250, assistedLivingAnnual: 75000, nursingHomeSemiPrivateMonthly: 11452, nursingHomePrivateMonthly: 14570 },
  { area: "Hanford-Corcoran", assistedLivingMonthly: null, assistedLivingAnnual: null, nursingHomeSemiPrivateMonthly: 11710, nursingHomePrivateMonthly: 12228 },
  { area: "Los Angeles-Long Beach-Anaheim", assistedLivingMonthly: 6600, assistedLivingAnnual: 79200, nursingHomeSemiPrivateMonthly: 10707, nursingHomePrivateMonthly: 11832 },
  { area: "Merced", assistedLivingMonthly: 5250, assistedLivingAnnual: 63000, nursingHomeSemiPrivateMonthly: 11528, nursingHomePrivateMonthly: 12151 },
  { area: "Modesto", assistedLivingMonthly: 6515, assistedLivingAnnual: 78180, nursingHomeSemiPrivateMonthly: 12805, nursingHomePrivateMonthly: 14843 },
  { area: "Napa", assistedLivingMonthly: 4605, assistedLivingAnnual: 55260, nursingHomeSemiPrivateMonthly: 11863, nursingHomePrivateMonthly: 14904 },
  { area: "Oxnard-Thousand Oaks-Ventura", assistedLivingMonthly: 7858, assistedLivingAnnual: 94290, nursingHomeSemiPrivateMonthly: 12167, nursingHomePrivateMonthly: 15999 },
  { area: "Redding", assistedLivingMonthly: 6456, assistedLivingAnnual: 77469, nursingHomeSemiPrivateMonthly: 13094, nursingHomePrivateMonthly: null },
  { area: "Riverside-San Bernardino-Ontario", assistedLivingMonthly: 6250, assistedLivingAnnual: 75000, nursingHomeSemiPrivateMonthly: 12167, nursingHomePrivateMonthly: 13992 },
  { area: "Sacramento-Roseville-Folsom", assistedLivingMonthly: 7750, assistedLivingAnnual: 93000, nursingHomeSemiPrivateMonthly: 13688, nursingHomePrivateMonthly: 19771 },
  { area: "Salinas", assistedLivingMonthly: 9500, assistedLivingAnnual: 114000, nursingHomeSemiPrivateMonthly: 19391, nursingHomePrivateMonthly: 27983 },
  { area: "San Diego-Chula Vista-Carlsbad", assistedLivingMonthly: 6820, assistedLivingAnnual: 81840, nursingHomeSemiPrivateMonthly: 12319, nursingHomePrivateMonthly: 16729 },
  { area: "San Francisco-Oakland-Fremont", assistedLivingMonthly: 8450, assistedLivingAnnual: 101400, nursingHomeSemiPrivateMonthly: 15208, nursingHomePrivateMonthly: 20896 },
  { area: "San Jose-Sunnyvale-Santa Clara", assistedLivingMonthly: 10495, assistedLivingAnnual: 125940, nursingHomeSemiPrivateMonthly: 14296, nursingHomePrivateMonthly: 18767 },
  { area: "San Luis Obispo-Paso Robles", assistedLivingMonthly: 9400, assistedLivingAnnual: 112800, nursingHomeSemiPrivateMonthly: 12167, nursingHomePrivateMonthly: null },
  { area: "Santa Cruz-Watsonville", assistedLivingMonthly: 7498, assistedLivingAnnual: 89970, nursingHomeSemiPrivateMonthly: null, nursingHomePrivateMonthly: null },
  { area: "Santa Maria-Santa Barbara", assistedLivingMonthly: 5500, assistedLivingAnnual: 66000, nursingHomeSemiPrivateMonthly: 14448, nursingHomePrivateMonthly: 17870 },
  { area: "Santa Rosa-Petaluma", assistedLivingMonthly: 7250, assistedLivingAnnual: 87000, nursingHomeSemiPrivateMonthly: 16121, nursingHomePrivateMonthly: 30417 },
  { area: "Stockton-Lodi", assistedLivingMonthly: 5791, assistedLivingAnnual: 69495, nursingHomeSemiPrivateMonthly: 11376, nursingHomePrivateMonthly: 13079 },
  { area: "Vallejo", assistedLivingMonthly: 7482, assistedLivingAnnual: 89778, nursingHomeSemiPrivateMonthly: 14570, nursingHomePrivateMonthly: 22919 },
  { area: "Visalia", assistedLivingMonthly: 6135, assistedLivingAnnual: 73620, nursingHomeSemiPrivateMonthly: 10494, nursingHomePrivateMonthly: 10646 },
  { area: "Yuba City", assistedLivingMonthly: 5423, assistedLivingAnnual: 65070, nursingHomeSemiPrivateMonthly: 13688, nursingHomePrivateMonthly: 14068 },
  { area: "California non-metro areas", assistedLivingMonthly: 5950, assistedLivingAnnual: 71400, nursingHomeSemiPrivateMonthly: 11406, nursingHomePrivateMonthly: 15208 },
];

export function formatUsd(n: number | null): string {
  return n == null ? "Not published" : `$${n.toLocaleString("en-US")}`;
}
