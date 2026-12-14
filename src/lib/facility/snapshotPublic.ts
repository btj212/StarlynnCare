import { peerPercentileNote } from "@/lib/facility/peerScore";
import { OR_PEER_COMPARISON_HIDDEN, isOregon } from "@/lib/facility/orHold";

/**
 * Rank keys that must not travel with a facility profile. A measured value
 * and its peer median stay. A missing figure is a boolean, not a percentile.
 */
const RANK_KEY = /^(grade|composite|percentile)$|_pct$|percentile$/i;

type MetricRow = {
  percentile?: number | null;
  figureMissing?: boolean;
};

function annotateMetrics(metrics: unknown): void {
  if (!metrics || typeof metrics !== "object") return;
  for (const metric of Object.values(metrics as Record<string, unknown>)) {
    if (!metric || typeof metric !== "object") continue;
    const row = metric as MetricRow;
    row.figureMissing = peerPercentileNote(row.percentile) != null;
  }
}

function stripRankKeys(value: unknown): unknown {
  if (Array.isArray(value)) return value.map(stripRankKeys);
  if (!value || typeof value !== "object") return value;
  const out: Record<string, unknown> = {};
  for (const [key, child] of Object.entries(value as Record<string, unknown>)) {
    if (RANK_KEY.test(key)) continue;
    out[key] = stripRankKeys(child);
  }
  return out;
}

const PEER_METRIC_KEYS = ["severity", "repeats", "frequency", "trajectory"] as const;

/**
 * Blank the four peer metrics for an Oregon home. Other states, and a call
 * with no state, return the same object. The SQL snapshot is not changed.
 */
export function hideOrPeerMetrics<T>(snapshot: T, state?: string | null): T {
  if (!OR_PEER_COMPARISON_HIDDEN || !isOregon(state)) return snapshot;
  if (snapshot == null || typeof snapshot !== "object") return snapshot;
  const copy = structuredClone(snapshot) as Record<string, unknown>;
  for (const blockKey of ["metrics", "memory_care_metrics"]) {
    const block = copy[blockKey];
    if (!block || typeof block !== "object") continue;
    const metrics = block as Record<string, unknown>;
    for (const key of PEER_METRIC_KEYS) {
      const cell = metrics[key];
      if (!cell || typeof cell !== "object") continue;
      const metric = cell as Record<string, unknown>;
      metric.value = null;
      metric.peer_median = null;
    }
  }
  copy.trajectory_series = null;
  copy.heatmap = null;
  return copy as T;
}

/**
 * The snapshot stored on a facility profile. Grade, composite, percentile,
 * any key ending in `percentile`, and any `*_pct` key are removed. Each
 * metric keeps a figureMissing flag so the page can still say "No peer
 * comparison". Pass `state` so an Oregon home also loses the metric values.
 */
export function snapshotForProfile<T>(snapshot: T, state?: string | null): T {
  const source = hideOrPeerMetrics(snapshot, state);
  if (source == null || typeof source !== "object") return source;
  const copy = structuredClone(source) as {
    metrics?: unknown;
    memory_care_metrics?: unknown;
  };
  annotateMetrics(copy.metrics);
  annotateMetrics(copy.memory_care_metrics);
  return stripRankKeys(copy) as T;
}
