/**
 * Two peer layers share a state and a bed-size group.
 * Overall is every publishable home. Memory care is serves_memory_care true.
 * A snapshot without `layer` is the live function: show that comparison,
 * and do not claim a memory-care-only cohort.
 */

import { hasAnyInspection } from "@/lib/facility/inspectionPresence";
import { listingBucket } from "@/lib/facility/productionAllowList";

export type SizeBand = "unknown" | "xs" | "small" | "medium" | "large" | "xl";

export type PeerSetShape = {
  n?: number | null;
  fallback_level?: number | null;
  definition?: string | null;
  layer?: string | null;
};

export type CohortLine = {
  kind: "legacy" | "overall" | "memory-care" | "nursing";
  n: number;
  /** Sentence naming the cohort and the real count. */
  line: string;
  /** True when this line comes from the stored snapshot, not a draft count. */
  fromSnapshot: boolean;
  /** This home's weighted citations per bed. Draft layers only. */
  severityValue?: number | null;
  /** Median of the same measure across this layer. Draft layers only. */
  severityMedian?: number | null;
};

export type DraftLayerFigures = {
  overallN: number;
  memoryCareN: number;
  severityValue: number | null;
  overallMedian: number | null;
  memoryCareMedian: number | null;
  /** Nursing homes are their own layer. Elder-care overall does not include them. */
  nursing?: boolean;
  nursingN?: number;
  nursingMedian?: number | null;
};

const MIN_PEERS = 10;

/**
 * Peer-comparison bed bands. Mirrors facility_snapshot in migration 0106.
 * beds == null is its own band and is never grouped with <= 6.
 */
export function sizeBand(beds: number | null | undefined): SizeBand {
  if (beds == null) return "unknown";
  if (beds <= 6) return "xs";
  if (beds <= 24) return "small";
  if (beds <= 60) return "medium";
  if (beds <= 100) return "large";
  return "xl";
}

export function cohortMeetsMinimum(n: number): boolean {
  return n >= MIN_PEERS;
}

function countPhrase(n: number, singular: string, plural: string): string {
  const noun = n === 1 ? singular : plural;
  return `compared to ${n.toLocaleString()} ${noun}`;
}

export function memoryCareCohortLine(n: number, stateName: string): string {
  return countPhrase(n, `${stateName} memory-care facility`, `${stateName} memory-care facilities`);
}

export function overallCohortLine(n: number, stateName: string): string {
  return countPhrase(n, `${stateName} licensed facility`, `${stateName} licensed facilities`);
}

export function nursingCohortLine(n: number, stateName: string): string {
  return countPhrase(n, `${stateName} nursing facility`, `${stateName} nursing facilities`);
}

/** Today's sentence. It does not say the cohort is memory-care only. */
export function legacyCohortLine(input: {
  n: number;
  stateName: string;
  fallbackLevel: number;
  beds: number | null;
}): string {
  const label = input.n > 0 ? input.n.toLocaleString() : "similar";
  if (input.fallbackLevel === 0 && input.beds != null) {
    return `${label} ${input.stateName} facilities with a similar number of beds.`;
  }
  return `${label} ${input.stateName} facilities.`;
}

export function peerComparisonLines(input: {
  stateName: string;
  servesMemoryCare: boolean;
  beds: number | null;
  peerSet: PeerSetShape | null | undefined;
  memoryCarePeerSet?: PeerSetShape | null;
  /** Counts and severity computed for the draft view when the migration is not applied. */
  draft?: DraftLayerFigures | null;
}): CohortLine[] {
  const peer = input.peerSet;
  const mcSet = input.memoryCarePeerSet;
  const newShape = peer?.layer === "overall" || mcSet?.layer === "memory-care";

  if (newShape) {
    const overallN = typeof peer?.n === "number" ? peer.n : 0;
    const lines: CohortLine[] = [];
    if (input.servesMemoryCare && mcSet && typeof mcSet.n === "number") {
      lines.push({
        kind: "memory-care",
        n: mcSet.n,
        line: memoryCareCohortLine(mcSet.n, input.stateName),
        fromSnapshot: true,
      });
    }
    lines.push({
      kind: "overall",
      n: overallN,
      line: overallCohortLine(overallN, input.stateName),
      fromSnapshot: true,
    });
    return lines;
  }

  if (input.draft) {
    if (input.draft.nursing) {
      const n = input.draft.nursingN ?? 0;
      return [
        {
          kind: "nursing",
          n,
          line: nursingCohortLine(n, input.stateName),
          fromSnapshot: false,
          severityValue: input.draft.severityValue,
          severityMedian: input.draft.nursingMedian,
        },
      ];
    }
    const lines: CohortLine[] = [];
    if (input.servesMemoryCare) {
      lines.push({
        kind: "memory-care",
        n: input.draft.memoryCareN,
        line: memoryCareCohortLine(input.draft.memoryCareN, input.stateName),
        fromSnapshot: false,
        severityValue: input.draft.severityValue,
        severityMedian: input.draft.memoryCareMedian,
      });
    }
    lines.push({
      kind: "overall",
      n: input.draft.overallN,
      line: overallCohortLine(input.draft.overallN, input.stateName),
      fromSnapshot: false,
      severityValue: input.draft.severityValue,
      severityMedian: input.draft.overallMedian,
    });
    return lines;
  }

  const n = typeof peer?.n === "number" ? peer.n : 0;
  return [
    {
      kind: "legacy",
      n,
      line: legacyCohortLine({
        n,
        stateName: input.stateName,
        fallbackLevel: peer?.fallback_level ?? 1,
        beds: input.beds,
      }),
      fromSnapshot: true,
    },
  ];
}

export type GateHome = {
  id: string;
  beds: number | null;
  servesMemoryCare: boolean;
  licenseStatus: string | null;
  mcReviewStatus: string | null;
  fresh: boolean;
  publishable: boolean;
  licenseStatusDetail?: string | null;
  licenseType?: string | null;
  stateCode: string;
  name?: string | null;
  facilityType?: string | null;
  orFacilityType?: string | null;
  waFacilityType?: string | null;
  moLevelOfCare?: string | null;
  /** Value rule for a home that is not already published, including memory care. */
  passesValue?: boolean;
  /**
   * Inspection rows ever. `0` keeps a live home through the freshness check.
   * Omit when the count is unknown; that does not publish a new home.
   */
  inspectionCount?: number;
};

const SUCCESSOR_NOTE =
  /StarlynnCare row [0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}/;

export function holdClosedSuccessor(status: string | null | undefined, detail: string | null | undefined): boolean {
  return (status ?? "").trim().toUpperCase() === "CLOSED" && SUCCESSOR_NOTE.test(detail ?? "") && !/previous StarlynnCare row/i.test(detail ?? "");
}

/**
 * Same rule as publishable_from_signals. The default list is the approved
 * production list. An explicit empty list, passed by a test, filters nothing.
 */
export function eligibleUnderNewGate(
  home: Omit<GateHome, "beds"> & { id?: string },
  allowlist?: Record<string, readonly string[]>,
): boolean {
  if (home.stateCode.toUpperCase() === "TX") return home.publishable;
  if (holdClosedSuccessor(home.licenseStatus, home.licenseStatusDetail)) return home.publishable;
  const licensed = home.licenseStatus === "LICENSED" || home.licenseStatus === "ON PROBATION";
  const reviewOk = home.mcReviewStatus !== "reviewed_reject";
  const neverInspected =
    home.publishable && home.inspectionCount != null && !hasAnyInspection(home.inspectionCount);
  if (!(licensed && reviewOk && (home.fresh || neverInspected))) return false;
  if (home.publishable) return true;
  const typeOk =
    allowlist !== undefined
      ? (allowlist[home.stateCode.toUpperCase()] ?? []).length === 0 ||
        (allowlist[home.stateCode.toUpperCase()] ?? []).includes((home.licenseType ?? "").trim())
      : listingBucket(home) !== "out";
  if (!typeOk) return false;
  return home.passesValue === true;
}

/**
 * Phone, street, lat/lng, a fresh visit, and report text or a deficiency.
 * Same pieces as new_home_rule_sql. A memory-care label is not one of them.
 */
export function valueRulePasses(input: {
  phone?: string | null;
  phoneOverride?: string | null;
  street?: string | null;
  latitude?: number | string | null;
  longitude?: number | string | null;
  freshVisit: boolean;
  reportOrDeficiency: boolean;
}): boolean {
  const phone = (input.phoneOverride || input.phone || "").trim();
  const street = (input.street || "").trim();
  const located =
    input.latitude != null && input.latitude !== "" && input.longitude != null && input.longitude !== "";
  return phone.length > 0 && street.length > 0 && located && input.freshVisit && input.reportOrDeficiency;
}

/**
 * Draft membership. Homes published today stay. Everyone else uses the
 * production list and the value rule. Texas unpublished homes stay out.
 */
export function inDraftCohort(home: GateHome): boolean {
  if (home.stateCode.toUpperCase() === "TX") return home.publishable;
  if (home.publishable) return true;
  return eligibleUnderNewGate(home);
}

export function draftCohortSizes(
  homes: GateHome[],
  band: SizeBand,
): { overall: number; memoryCare: number; nursing: number } {
  const eligible = homes.filter(
    (home) => inDraftCohort(home) && sizeBand(home.beds) === band && hasAnyInspection(home.inspectionCount),
  );
  const nursing = eligible.filter((home) => listingBucket(home) === "nursing");
  const elder = eligible.filter((home) => listingBucket(home) === "elder");
  return {
    overall: elder.length,
    memoryCare: elder.filter((home) => home.servesMemoryCare).length,
    nursing: nursing.length,
  };
}

/**
 * Draft peer block. A heading appears only with the home's figure and the
 * cohort median under it. Fewer than 10 peers uses the under-minimum text.
 */
export function layerPresentation(line: CohortLine): { heading: string; figure: string | null } | null {
  if (line.fromSnapshot) return null;
  if (cohortMeetsMinimum(line.n) && line.severityValue != null && line.severityMedian != null) {
    return {
      heading: line.line,
      figure: `Weighted citations per bed ${line.severityValue.toFixed(2)}. The cohort median is ${line.severityMedian.toFixed(2)}.`,
    };
  }
  if (!cohortMeetsMinimum(line.n)) {
    return {
      heading: `A comparison needs at least 10 homes. ${line.line}.`,
      figure: null,
    };
  }
  return null;
}

/**
 * Units a record-chart line is allowed to use.
 * Bars mark a month that has a citation. The draft peer median is
 * weighted citations per bed, which is not that unit.
 */
export type DraftChartMedianUnit = "citations-per-month" | "weighted-citations-per-bed";

/**
 * Draft chart legend. A dashed line is drawn only for a median counted in
 * citations per month, for the same cohort as the peer block. Any other
 * unit, including weighted citations per bed, returns null so the line is omitted.
 */
export function draftChartMedianLabel(input: {
  unit: DraftChartMedianUnit;
  stateName: string;
  servesMemoryCare: boolean;
  n: number;
  median: number | null;
}): string | null {
  if (input.unit !== "citations-per-month") return null;
  if (!cohortMeetsMinimum(input.n) || input.median == null) return null;
  const who = input.servesMemoryCare
    ? `${input.stateName} memory-care facilities`
    : `${input.stateName} licensed facilities`;
  return `Median among ${input.n.toLocaleString("en-US")} ${who} · dashed`;
}

/** Draft direct answer. Names the layer the peer block leads with. */
export function nursingSectionTitle(cityName: string): string {
  return `Licensed nursing homes in ${cityName}`;
}

export function draftNamedCohortSentence(input: {
  stateName: string;
  servesMemoryCare: boolean;
  figures: DraftLayerFigures;
}): string | null {
  if (input.figures.nursing) {
    const n = input.figures.nursingN ?? 0;
    const median = input.figures.nursingMedian;
    if (!cohortMeetsMinimum(n) || input.figures.severityValue == null || median == null) return null;
    const value = input.figures.severityValue.toFixed(2);
    return `Weighted citations per bed: ${value}, against a median of ${median.toFixed(2)} among ${n.toLocaleString("en-US")} ${input.stateName} nursing facilities`;
  }
  const memoryCare = input.servesMemoryCare;
  const n = memoryCare ? input.figures.memoryCareN : input.figures.overallN;
  const median = memoryCare ? input.figures.memoryCareMedian : input.figures.overallMedian;
  if (!cohortMeetsMinimum(n) || input.figures.severityValue == null || median == null) return null;
  const who = memoryCare
    ? `${input.stateName} memory-care homes of similar size`
    : `${input.stateName} licensed homes of similar size`;
  const value = input.figures.severityValue.toFixed(2);
  return `Weighted citations per bed: ${value}, against a median of ${median.toFixed(2)} among ${n.toLocaleString("en-US")} ${who}`;
}

export type CohortMember = {
  id: string;
  inspectionCount: number | null;
  /** Weighted citations per bed. An empty file is not scored as zero. */
  severity: number;
};

function medianOf(values: number[]): number | null {
  if (values.length === 0) return null;
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  if (sorted.length % 2 === 1) return sorted[mid] ?? null;
  const left = sorted[mid - 1];
  const right = sorted[mid];
  if (left == null || right == null) return null;
  return (left + right) / 2;
}

/**
 * Peer N, median, and severity percentile. A home with zero inspection rows
 * is left out of all three. Percentile matches the snapshot: lower severity
 * is better, and (1 - percent_rank) * 100. Ties share the lower rank.
 */
export function cohortSeverityStats(members: CohortMember[]): {
  ids: string[];
  n: number;
  median: number | null;
  percentileById: Record<string, number | null>;
} {
  const peers = members.filter((member) => hasAnyInspection(member.inspectionCount));
  const values = peers.map((peer) => peer.severity);
  const n = peers.length;
  const percentileById: Record<string, number | null> = {};
  const distinct = new Set(values);
  for (const peer of peers) {
    if (n < 2 || distinct.size < 2) {
      percentileById[peer.id] = null;
      continue;
    }
    const rank = 1 + values.filter((value) => value < peer.severity).length;
    percentileById[peer.id] = Math.round((1 - (rank - 1) / (n - 1)) * 100);
  }
  return {
    ids: peers.map((peer) => peer.id),
    n,
    median: medianOf(values),
    percentileById,
  };
}

export function cohortSizes(
  homes: GateHome[],
  band: SizeBand,
  allowlist?: Record<string, readonly string[]>,
): { overall: number; memoryCare: number; nursing: number } {
  const eligible = homes.filter(
    (home) =>
      eligibleUnderNewGate(home, allowlist) &&
      sizeBand(home.beds) === band &&
      hasAnyInspection(home.inspectionCount),
  );
  const nursing = eligible.filter((home) => listingBucket(home) === "nursing");
  const elder = eligible.filter((home) => listingBucket(home) === "elder");
  return {
    overall: elder.length,
    memoryCare: elder.filter((home) => home.servesMemoryCare).length,
    nursing: nursing.length,
  };
}

/** Memory-care section membership for a city list. Non-members are the other list. */
export function inMemoryCareList(input: {
  servesMemoryCare: boolean;
  memoryCareDisclosureFiled?: boolean;
  txAlzheimerCertified?: boolean;
}): boolean {
  return input.servesMemoryCare || Boolean(input.memoryCareDisclosureFiled) || Boolean(input.txAlzheimerCertified);
}

export function otherLicensedSectionTitle(cityName: string): string {
  return `Other licensed assisted living and residential care homes in ${cityName}`;
}

export const COHORT_MIGRATION_NOTE =
  "Cohort counts computed from the license file. The snapshot update is not applied.";
