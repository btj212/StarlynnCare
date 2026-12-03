import type { FacilityProfile } from "@/lib/facility/loadFacilityProfile";
import { metricCellDisplay, peerPercentileNote } from "@/lib/facility/peerScore";
import { SectionHead } from "@/components/editorial/SectionHead";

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
  const { facility, snapshot, state, cfg } = profile;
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

  const trajectoryNote = snapshot ? peerPercentileNote(snapshot.metrics.trajectory.percentile) : null;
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
        {noRows || figuresNotReady ? (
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
                  : fewPeers
                    ? <>A comparison needs at least 10 homes.</>
                    : <>Compared to {peerTitle}</>
            }
            deck={
              txNoWindow || olderOnly
                ? undefined
                : fewPeers
                  ? `${careLabel.charAt(0).toUpperCase() + careLabel.slice(1)} · ${cfg.agencyLong}. A comparison needs at least 10 homes in the same care setting.`
                  : `${careLabel.charAt(0).toUpperCase() + careLabel.slice(1)} · ${cfg.inspectionWindowMonths}-month window. The figure is this home's measure against the similar-size peer median.` +
                    ` Source: ${cfg.agencyLong}.`
            }
            invert
          />
        )}

        {emptyBody ? (
          <div className="rounded-sm bg-paper-2/10 px-6 py-8 text-center text-paper/60 font-[family-name:var(--font-mono)] text-[13px] tracking-wide">
            {emptyBody}
          </div>
        ) : fewPeers ? (
          <div className="rounded-sm bg-paper-2/10 px-6 py-8 text-center text-paper/60 font-[family-name:var(--font-mono)] text-[13px] tracking-wide">
            Not enough homes in this care setting for a comparison. The inspection record below is the record.
          </div>
        ) : snapshot && snapshot.has_inspections && peerN >= 10 ? (
          <>
            <div className="grid gap-1 md:grid-cols-3">
              <MetricCell
                label="Severity"
                value={snapshot.metrics.severity.value}
                peerMedian={snapshot.metrics.severity.peer_median}
                percentile={snapshot.metrics.severity.percentile}
                caption="weighted citations per bed · peer median"
              />
              <MetricCell
                label="Repeat share"
                value={snapshot.metrics.repeats.value}
                peerMedian={snapshot.metrics.repeats.peer_median}
                percentile={snapshot.metrics.repeats.percentile}
                caption="repeat deficiencies as a share of total · peer median"
              />
              <MetricCell
                label="Frequency"
                value={snapshot.metrics.frequency.value}
                peerMedian={snapshot.metrics.frequency.peer_median}
                percentile={snapshot.metrics.frequency.percentile}
                caption="deficiencies per inspection · peer median"
              />
            </div>
            {trajectoryNote ? (
              <p className="mt-5 font-[family-name:var(--font-mono)] text-[13px] tracking-[0.04em] text-paper/70">
                {trajectoryNote}
              </p>
            ) : null}
            <p className="mt-5 font-[family-name:var(--font-mono)] text-[11px] text-paper/50 tracking-[0.06em] leading-relaxed">
              {snapshot.severity_measured === false
                ? `${cfg.agencyShort} does not record a severity on these findings. The other figures are this home's measure against the similar-size peer median over ${cfg.inspectionWindowMonths} months.`
                : `Figures are this home's measure against the similar-size peer median over ${cfg.inspectionWindowMonths} months (${cfg.agencyShort}). A lower weighted-citation figure means fewer citations per bed.`}
            </p>
          </>
        ) : null}
      </div>
    </section>
  );
}
