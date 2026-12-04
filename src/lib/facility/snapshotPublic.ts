import { peerPercentileNote } from "@/lib/facility/peerScore";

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

/**
 * The snapshot stored on a facility profile. Grade, composite, percentile,
 * any key ending in `percentile`, and any `*_pct` key are removed. Each
 * metric keeps a figureMissing flag so the page can still say "No peer
 * comparison".
 */
export function snapshotForProfile<T>(snapshot: T): T {
  if (snapshot == null || typeof snapshot !== "object") return snapshot;
  const copy = structuredClone(snapshot) as {
    metrics?: unknown;
    memory_care_metrics?: unknown;
  };
  annotateMetrics(copy.metrics);
  annotateMetrics(copy.memory_care_metrics);
  return stripRankKeys(copy) as T;
}
