import type { FacilityProfile, SnapshotPayload } from "@/lib/facility/loadFacilityProfile";
import { hasAnyInspection } from "@/lib/facility/inspectionPresence";
import { metricCellDisplay, NO_PEER_COMPARISON, peerPercentileNote } from "@/lib/facility/peerScore";
import { OR_PEER_COMPARISON_HIDDEN, isOregon } from "@/lib/facility/orHold";
import { SectionHead } from "@/components/editorial/SectionHead";
import {
  COHORT_MIGRATION_NOTE,
  cohortMeetsMinimum,
  layerPresentation,
  peerComparisonLines,
  type CohortLine,
} from "@/lib/facility/peerCohort";
import { severityFigureSupported } from "@/lib/facility/pageCopy";

const CARE_LABEL: Record<string, string> = {
  rcfe_memory_care: "RCFE memory care",
  rcfe_general: "RCFE",
  alf_memory_care: "ALF memory care",
  alf_general: "ALF",
  snf_general: "SNF",
  snf_dementia_scu: "SNF dementia care",
  ccrc: "CCRC",
  unknown: "care",
};

type MetricCellProps = {
  label: string;
  value: number | null | undefined;
  peerMedian: number | null | undefined;
  caption: string;
  percentile: number | null | undefined;
};

/** A stored flag wins. A raw RPC row still uses its percentile, then that number is not printed. */
function notePercentile(metric: {
  percentile?: number | null;
  figureMissing?: boolean;
} | null | undefined): number | null {
  if (!metric) return null;
  if (typeof metric.figureMissing === "boolean") return metric.figureMissing ? null : 1;
  return metric.percentile ?? null;
}

function comparisonFootnote(input: {
  measured: boolean;
  beds: number | null | undefined;
  agencyShort: string;
  windowMonths: number;
  against: string;
}): string {
  if (!input.measured) {
    return `Most homes in this comparison group have no severity on file, so severity is not compared. The other figures are this home's measure against ${input.against} over ${input.windowMonths} months.`;
  }
  if (input.beds == null) {
    return `Bed count is not in the state file, so a per-bed figure is not compared. The other figures are this home's measure against ${input.against} over ${input.windowMonths} months.`;
  }
  return `Figures are this home's measure against ${input.against} over ${input.windowMonths} months (${input.agencyShort}). A lower weighted-citation figure means fewer citations per bed.`;
}

function PeerMetricGrid({
  metrics,
  measured,
  memoryCareMeasured,
  beds,
  agencyShort,
  windowMonths,
  against,
}: {
  metrics: NonNullable<SnapshotPayload["metrics"]>;
  measured: boolean;
  memoryCareMeasured?: boolean | null;
  beds: number | null | undefined;
  agencyShort: string;
  windowMonths: number;
  against: string;
}) {
  const showSeverity = severityFigureSupported({
    severityMeasured: measured,
    memoryCareSeverityMeasured: memoryCareMeasured,
    beds,
  });
  return (
    <>
      <div className={`mt-4 grid gap-1 ${showSeverity ? "md:grid-cols-3" : "md:grid-cols-2"}`}>
        {showSeverity ? (
          <MetricCell
            label="Severity"
            value={metrics.severity.value}
            peerMedian={metrics.severity.peer_median}
            percentile={notePercentile(metrics.severity)}
            caption="weighted citations per bed · peer median"
          />
        ) : null}
        <MetricCell
          label="Repeat share"
          value={metrics.repeats.value}
          peerMedian={metrics.repeats.peer_median}
          percentile={notePercentile(metrics.repeats)}
          caption="repeat deficiencies as a share of total · peer median"
        />
        <MetricCell
          label="Frequency"
          value={metrics.frequency.value}
          peerMedian={metrics.frequency.peer_median}
          percentile={notePercentile(metrics.frequency)}
          caption="deficiencies per inspection · peer median"
        />
      </div>
      <p className="mt-5 font-[family-name:var(--font-mono)] text-[11px] text-paper/50 tracking-[0.06em] leading-relaxed">
        {comparisonFootnote({ measured, beds, agencyShort, windowMonths, against })}
      </p>
    </>
  );
}

function LayerFigures({
  line,
  snapshot,
  agencyShort,
  windowMonths,
  beds,
}: {
  line: CohortLine;
  snapshot: SnapshotPayload | null;
  agencyShort: string;
  windowMonths: number;
  beds: number | null | undefined;
}) {
  if (!line.fromSnapshot) {
    const view = layerPresentation(line);
    if (!view?.figure) return null;
    return (
      <p className="mt-4 font-[family-name:var(--font-mono)] text-[15px] tracking-[0.04em] text-paper">
        {view.figure}
      </p>
    );
  }
  if (!cohortMeetsMinimum(line.n)) {
    return (
      <div className="mt-4 rounded-sm bg-paper-2/10 px-6 py-8 text-center text-paper/60 font-[family-name:var(--font-mono)] text-[13px] tracking-wide">
        A comparison needs at least 10 homes. {line.line}.
      </div>
    );
  }
  const metrics =
    line.kind === "memory-care"
      ? snapshot?.memory_care_metrics
      : line.kind === "overall" && snapshot?.peer_set.layer === "overall"
        ? snapshot.metrics
        : null;
  if (!line.fromSnapshot || !metrics) {
    return (
      <p className="mt-4 font-[family-name:var(--font-mono)] text-[13px] tracking-[0.04em] text-paper/70">
        {COHORT_MIGRATION_NOTE}
      </p>
    );
  }
  const measured =
    line.kind === "memory-care"
      ? snapshot?.memory_care_severity_measured !== false
      : snapshot?.severity_measured !== false;
  return (
    <PeerMetricGrid
      metrics={metrics}
      measured={measured}
      memoryCareMeasured={snapshot?.memory_care_severity_measured}
      beds={beds}
      agencyShort={agencyShort}
      windowMonths={windowMonths}
      against="that cohort's median"
    />
  );
}

function MetricCell({ label, value, peerMedian, caption, percentile }: MetricCellProps) {
  const display = metricCellDisplay({ label, value, peerMedian, caption, percentile });

  return (
    <div className="bg-paper-2 p-7 pb-6">
      <div className="mb-4 font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.16em] text-ink-3">
        {display.label}
      </div>
      {display.value ? (
        <div className="font-[family-name:var(--font-display)] text-[64px] leading-[0.9] tracking-[-0.04em] text-ink">
          {display.value}
        </div>
      ) : null}
      {display.caption ? (
        <div className="mt-4 font-[family-name:var(--font-display)] text-[16px] italic leading-[1.3] text-ink-2">
          {display.caption}
        </div>
      ) : null}
      {display.note ? (
        <div className="mt-4 font-[family-name:var(--font-mono)] text-[13px] tracking-[0.04em] text-ink-2">
          {display.note}
        </div>
      ) : null}
    </div>
  );
}

export function FacilityPeerRank({ profile }: { profile: FacilityProfile }) {
  // A failed citation read is not a comparison, and it is not a clean record.
  if (profile.degraded) return null;
  // A known empty file has no comparison. An omitted count is not that file.
  if (profile.totals.inspectionRows != null && !hasAnyInspection(profile.totals.inspectionRows)) return null;
  const { facility, snapshot, state, cfg } = profile;
  const metricsBlank =
    snapshot?.metrics?.severity?.value == null &&
    snapshot?.metrics?.repeats?.value == null &&
    snapshot?.metrics?.frequency?.value == null &&
    snapshot?.metrics?.trajectory?.value == null;
  if (OR_PEER_COMPARISON_HIDDEN && isOregon(state.code) && metricsBlank) {
    return (
      <section id="peer-comparison" className="border-b border-paper-rule bg-ink py-16 text-paper">
        <div className="mx-auto max-w-[1280px] px-4 sm:px-6 md:px-[60px]">
          <p className="m-0 font-[family-name:var(--font-mono)] text-[13px] tracking-[0.04em] text-paper/80">
            {NO_PEER_COMPARISON}
          </p>
        </div>
      </section>
    );
  }
  const careLabel =
    state.code === "CO" && facility.care_category === "alf_memory_care"
      ? "assisted living memory care"
      : state.code === "CO" && facility.care_category === "alf_general"
        ? "assisted living"
        : state.code === "CO" && facility.care_category === "snf_dementia_scu"
          ? "nursing home memory care"
          : state.code === "CO" && facility.care_category === "snf_general"
            ? "nursing home"
            : CARE_LABEL[facility.care_category] ?? "care";
  const peerN = snapshot?.peer_set.n ?? 0;
  const fallbackLevel = snapshot?.peer_set.fallback_level ?? 1;
  // Null beds are grouped with the small bucket by the snapshot function.
  // Illinois does not publish bed counts, so that group is not a bed match.
  const bedNormalized = fallbackLevel === 0 && facility.beds != null;
  const lines = peerComparisonLines({
    stateName: state.name,
    servesMemoryCare:
      facility.serves_memory_care === true || profile.memoryCareBasis?.kind === "memory-care",
    beds: facility.beds,
    peerSet: snapshot?.peer_set,
    memoryCarePeerSet: snapshot?.memory_care_peer_set,
    draft: profile.draftCohorts,
  });
  const legacyOnly = lines.every((line) => line.kind === "legacy");
  const draftLayers = lines.some((line) => !line.fromSnapshot);
  const draftViews = draftLayers
    ? lines.flatMap((line) => {
        const view = layerPresentation(line);
        return view ? [view] : [];
      })
    : [];
  const plainCare =
    profile.memoryCareBasis?.kind === "memory-care"
      ? careLabel
      : careLabel.replace(/memory care/gi, "care").replace(/\s+/g, " ").trim();

  const trajectoryNote = snapshot ? peerPercentileNote(notePercentile(snapshot.metrics.trajectory)) : null;
  const peerNLabel = peerN > 0 ? peerN.toLocaleString() : "similar";
  const peerTitle = bedNormalized
    ? <><em>{peerNLabel} {state.name} facilities with a similar number of beds.</em></>
    : <><em>{peerNLabel} {state.name} facilities.</em></>;

  // The profile already loaded these counts. No extra query.
  const pageHasWindowVisits =
    profile.inspections.length > 0 || profile.totals.inspections > 0;
  const noWindow = (!snapshot || !snapshot.has_inspections) && !pageHasWindowVisits;
  const hasOlderVisits =
    profile.hiddenOlderCount > 0 || profile.gateInspections.length > 0;
  const txNoWindow = noWindow && state.code === "TX";
  const olderOnly = noWindow && !txNoWindow && hasOlderVisits;
  const noRows = noWindow && !txNoWindow && !hasOlderVisits;
  // A visit is on the page, but this snapshot was built before it. Peer size
  // from that snapshot is not a comparison, and it is not "fewer than 10 homes."
  const figuresNotReady =
    !draftLayers &&
    pageHasWindowVisits && (!snapshot || !snapshot.has_inspections) && peerN >= 10;
  const fewPeers =
    (Boolean(snapshot?.has_inspections) || pageHasWindowVisits) && peerN < 10;
  const emptyBody = txNoWindow
    ? "Texas HHS has not published recent inspection results for this home, so we can't compare it with peers."
    : olderOnly
      ? "The inspection visits we hold for this home are older than the last 3 years, so we can't compare it with peers on that window."
      : noRows
        ? "We don't hold any inspection records for this home, so we can't compare it with peers."
        : figuresNotReady
          ? "Peer figures for this home have not been calculated for its latest inspections yet."
          : null;

  return (
    <section id="peer" className="scroll-mt-36 md:scroll-mt-28 bg-ink py-16 text-paper">
      <div className="mx-auto max-w-[1280px] px-4 md:px-8">
        {(noRows || figuresNotReady) && !(draftLayers && draftViews.length > 0) ? (
          <div className="mb-8 md:mb-12">
            <div className="font-[family-name:var(--font-sans)] text-[13px] font-semibold uppercase tracking-[0.14em] text-gold">
              Peer Comparison
            </div>
          </div>
        ) : (
          <SectionHead
            label="Peer Comparison"
            title={
              txNoWindow
                ? <>No recent published results to compare.</>
                : olderOnly
                  ? <>No inspections in the last 3 years to compare.</>
                  : fewPeers && legacyOnly
                    ? <>A comparison needs at least 10 homes.</>
                    : legacyOnly
                      ? <>Compared to {peerTitle}</>
                      : draftLayers
                        ? <>{draftViews[0]?.heading ?? "Peer comparison"}</>
                        : <>{lines[0]?.line}</>
            }
            deck={
              txNoWindow || olderOnly
                ? undefined
                : !legacyOnly
                  ? `${plainCare.charAt(0).toUpperCase() + plainCare.slice(1)} · ${cfg.inspectionWindowMonths}-month window. Source: ${cfg.agencyLong}.`
                  : fewPeers
                  ? `${plainCare.charAt(0).toUpperCase() + plainCare.slice(1)} · ${cfg.agencyLong}. A comparison needs at least 10 homes in the same care setting.`
                  : `${plainCare.charAt(0).toUpperCase() + plainCare.slice(1)} · ${cfg.inspectionWindowMonths}-month window. The figure is this home's measure against the similar-size peer median.` +
                    ` Source: ${cfg.agencyLong}.`
            }
            invert
          />
        )}

        {emptyBody && !(draftLayers && draftViews.length > 0) ? (
          <div className="rounded-sm bg-paper-2/10 px-6 py-8 text-center text-paper/60 font-[family-name:var(--font-mono)] text-[13px] tracking-wide">
            {emptyBody}
          </div>
        ) : draftLayers ? (
          <div className="space-y-10">
            {draftViews.map((view, index) => (
              <div key={view.heading}>
                {index > 0 ? (
                  <h3 className="font-[family-name:var(--font-display)] text-[28px] italic leading-tight text-paper">
                    {view.heading}
                  </h3>
                ) : null}
                {view.figure ? (
                  <p className="mt-4 font-[family-name:var(--font-mono)] text-[15px] tracking-[0.04em] text-paper">
                    {view.figure}
                  </p>
                ) : null}
              </div>
            ))}
            <p className="font-[family-name:var(--font-mono)] text-[12px] tracking-[0.04em] text-paper/60">
              {COHORT_MIGRATION_NOTE}
            </p>
          </div>
        ) : !legacyOnly ? (
          <div className="space-y-10">
            {lines.map((line, index) => (
              <div key={line.kind}>
                {index > 0 ? (
                  <h3 className="font-[family-name:var(--font-display)] text-[28px] italic leading-tight text-paper">
                    {line.line}
                  </h3>
                ) : null}
                <LayerFigures
                  line={line}
                  snapshot={snapshot}
                  agencyShort={cfg.agencyShort}
                  windowMonths={cfg.inspectionWindowMonths}
                  beds={facility.beds}
                />
              </div>
            ))}
          </div>
        ) : fewPeers ? (
          <div className="rounded-sm bg-paper-2/10 px-6 py-8 text-center text-paper/60 font-[family-name:var(--font-mono)] text-[13px] tracking-wide">
            Not enough homes in this care setting for a comparison. The inspection record below is the record.
          </div>
        ) : snapshot && snapshot.has_inspections && peerN >= 10 ? (
          <>
            <PeerMetricGrid
              metrics={snapshot.metrics}
              measured={snapshot.severity_measured !== false}
              memoryCareMeasured={snapshot.memory_care_severity_measured}
              beds={facility.beds}
              agencyShort={cfg.agencyShort}
              windowMonths={cfg.inspectionWindowMonths}
              against="the similar-size peer median"
            />
            {trajectoryNote ? (
              <p className="mt-5 font-[family-name:var(--font-mono)] text-[13px] tracking-[0.04em] text-paper/70">
                {trajectoryNote}
              </p>
            ) : null}
          </>
        ) : null}
      </div>
    </section>
  );
}
