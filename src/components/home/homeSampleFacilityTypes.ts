import type { CareCategory } from "@/lib/types";
import { peerPercentileNote } from "@/lib/facility/peerScore";
import { OR_PEER_COMPARISON_HIDDEN, isOregon } from "@/lib/facility/orHold";
import { severityFigureSupported } from "@/lib/facility/pageCopy";

/** Homepage rotating sample card (§02) — measured inspection figures only. */
export type HomeSampleFacility = {
  id: string;
  name: string;
  city: string | null;
  state_code: string;
  slug: string;
  city_slug: string;
  license_number?: string | null;
  beds?: number | null;
  care_category: CareCategory;
  /** Weighted citations per bed. Null when the peer set has fewer than 10 homes. */
  severityValue: number | null;
  severityPeerMedian: number | null;
  repeatsValue: number | null;
  repeatsPeerMedian: number | null;
  frequencyValue: number | null;
  frequencyPeerMedian: number | null;
  /**
   * True when a measured figure is missing, so the card can print
   * "No peer comparison" without receiving a percentile.
   */
  peerFigureMissing: boolean;
};

type MetricTriple = {
  value?: number | null;
  percentile?: number | null;
  peer_median?: number | null;
};

function asSnapshot(snap: unknown): {
  peer_set?: { n?: number } | null;
  severity_measured?: boolean | null;
  memory_care_severity_measured?: boolean | null;
  metrics?: {
    severity?: MetricTriple;
    repeats?: MetricTriple;
    frequency?: MetricTriple;
  } | null;
} | null {
  if (!snap || typeof snap !== "object") return null;
  return snap as {
    peer_set?: { n?: number } | null;
    severity_measured?: boolean | null;
    memory_care_severity_measured?: boolean | null;
    metrics?: {
      severity?: MetricTriple;
      repeats?: MetricTriple;
      frequency?: MetricTriple;
    } | null;
  };
}

/** Snapshot fields the sample card is allowed to print. Thin peer sets print nothing. */
export function comparisonFieldsFromSnapshot(
  snap: unknown,
  beds?: number | null,
  state?: string | null,
): Pick<
  HomeSampleFacility,
  | "severityValue"
  | "severityPeerMedian"
  | "repeatsValue"
  | "repeatsPeerMedian"
  | "frequencyValue"
  | "frequencyPeerMedian"
  | "peerFigureMissing"
> {
  const parsed = asSnapshot(snap);
  const ready = (parsed?.peer_set?.n ?? 0) >= 10;
  const pair = (metric: MetricTriple | undefined) =>
    ready
      ? { value: metric?.value ?? null, median: metric?.peer_median ?? null }
      : { value: null, median: null };
  const showPerBed = severityFigureSupported({
    severityMeasured: parsed?.severity_measured,
    memoryCareSeverityMeasured: parsed?.memory_care_severity_measured,
    beds,
  });
  const severity = showPerBed ? pair(parsed?.metrics?.severity) : { value: null, median: null };
  const repeats = pair(parsed?.metrics?.repeats);
  const frequency = pair(parsed?.metrics?.frequency);
  const repPctRaw = parsed?.metrics?.repeats?.percentile ?? null;
  const repMedian = parsed?.metrics?.repeats?.peer_median ?? null;
  const repPct = repMedian === 0 && repPctRaw === 100 ? null : repPctRaw;
  const figureMissing = [
    parsed?.metrics?.severity?.percentile ?? null,
    repPct,
    parsed?.metrics?.frequency?.percentile ?? null,
  ].some((value) => peerPercentileNote(value) != null);
  const fields = {
    severityValue: severity.value,
    severityPeerMedian: severity.median,
    repeatsValue: repeats.value,
    repeatsPeerMedian: repeats.median,
    frequencyValue: frequency.value,
    frequencyPeerMedian: frequency.median,
    peerFigureMissing: figureMissing,
  };
  if (OR_PEER_COMPARISON_HIDDEN && isOregon(state)) {
    return {
      severityValue: null,
      severityPeerMedian: null,
      repeatsValue: null,
      repeatsPeerMedian: null,
      frequencyValue: null,
      frequencyPeerMedian: null,
      peerFigureMissing: true,
    };
  }
  return fields;
}
