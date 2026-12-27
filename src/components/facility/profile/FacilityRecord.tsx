import { Fragment } from "react";
import type { FacilityProfile, TimelinePoint, ScopeSeverityCell } from "@/lib/facility/loadFacilityProfile";
import { SectionHead } from "@/components/editorial/SectionHead";
import { NOT_FINISHED_LABEL, unfinishedInspectionSentence } from "@/lib/facility/unfinishedInspection";
import { visitKindLabel } from "@/lib/facility/visitLabel";
import { agencyLabelForInspection } from "@/lib/states/profileConfig";
import { formatInspectionListDate } from "@/lib/format/formatRecordDate";
import { hasAnyInspection } from "@/lib/facility/inspectionPresence";
import {
  citationRecordPhrase,
  NO_INSPECTION_DATA_AVAILABLE,
  scopeGridAbsenceLabel,
  timelineAbsenceLabel,
  visitAbsenceLabel,
} from "@/lib/facility/pageCopy";
import {
  OR_COUNTS_WITHHELD_LONG,
  OR_PEER_COMPARISON_HIDDEN,
  isOregon,
  orHomeWithholdsCitationClaims,
  orVisitStoredCountLine,
} from "@/lib/facility/orHold";
import { OrRegulatoryActionsList, OrViolationsList } from "@/components/facility/profile/OrViolationsList";
import { INSPECTION_RECORDS_UNAVAILABLE } from "@/lib/facility/recordAvailability";
import { TEXAS_RECENT_RESULTS, texasRecentResultsUnpublished, texasRegulatorRecordUrl } from "@/lib/facility/texasRecord";
import { listedOlderVisits } from "@/lib/facility/olderVisits";
import { draftChartMedianLabel } from "@/lib/facility/peerCohort";
import { OlderVisits } from "./OlderVisits";

// ─── Timeline rail ─────────────────────────────────────────────────────────

function TimelineRail({
  timeline,
  windowMonths,
  draftLegend,
  citationAbsence,
}: {
  timeline: TimelinePoint[];
  windowMonths: number;
  /** Null when this state has not published a citation count for the window. */
  citationAbsence: string | null;
  /**
   * Undefined on production, which keeps the snapshot legend.
   * A string names the draft cohort. Null means the draft layer is not ready,
   * so the dashed line is omitted.
   */
  draftLegend?: string | null;
}) {
  if (timeline.length === 0) {
    return (
      <div className="flex h-[130px] items-center justify-center border-b border-ink">
        <span className="font-[family-name:var(--font-mono)] text-[12px] text-ink-3 tracking-wide">No inspection activity in this window.</span>
      </div>
    );
  }

  const lastCited = [...timeline].reverse().find((p) => p.cited);
  const lastCitedLabel = lastCited
    ? (() => {
        const [y, mo] = lastCited.month.split("-");
        const d = new Date(parseInt(y), parseInt(mo) - 1);
        return d.toLocaleString("en-US", { month: "short", year: "numeric" }).toUpperCase();
      })()
    : null;

  const peerMedianY = 50; // visual mid-point of the rail (percentage)
  const draftChart = draftLegend !== undefined;
  const showDashed = draftLegend !== null;

  // Production only. This score comes from the stored snapshot series.
  const repPeerMedian = draftChart
    ? null
    : (() => {
        const vals = [...timeline].reverse().map((p) => p.peerMedianScore).filter((v) => v > 0);
        return vals[0] ?? null;
      })();
  const legend = draftLegend
    ? draftLegend
    : draftChart
      ? null
      : repPeerMedian !== null
        ? `Peer median ${repPeerMedian.toFixed(0)} · dashed`
        : "Peer median shown dashed";

  const lastPoint = timeline[timeline.length - 1];
  const isLastCurrent = lastPoint?.isCurrent ?? false;

  // Axis labels
  const firstMonth = timeline[0]?.month ?? "";
  const lastMonth = timeline[timeline.length - 1]?.month ?? "";
  const fmtAxis = (m: string) => {
    const [y, mo] = m.split("-");
    const d = new Date(parseInt(y), parseInt(mo) - 1);
    return d.toLocaleString("en-US", { month: "short", year: "numeric" });
  };

  const lastCitedIdx = lastCited
    ? timeline.findIndex((p) => p.month === lastCited.month)
    : -1;

  return (
    <div className="space-y-3">
      <div className="flex items-end justify-between">
        <div className="font-[family-name:var(--font-mono)] text-[10px] tracking-[0.06em] text-ink-3">
          {legend}
        </div>
        <div className="max-w-[38ch] text-right font-[family-name:var(--font-display)] text-[17px] italic text-ink-2">
          {lastCited == null
            ? citationAbsence
            : draftChart
              ? lastCitedLabel
                ? `Last citation: ${lastCitedLabel}.`
                : ""
              : `${lastCitedLabel ? `Last citation: ${lastCitedLabel}.` : ""} Compared against peer median (dashed).`}
        </div>
      </div>

      {/* Rail */}
      <div className="relative h-[130px] border-b border-ink">
        {showDashed ? (
          <>
            <div
              className="absolute left-0 right-0 border-t border-dashed border-ink-4"
              style={{ top: `${peerMedianY}%` }}
            />
            <div
              className="absolute right-1 font-[family-name:var(--font-mono)] text-[9.5px] text-ink-3 tracking-[0.06em]"
              style={{ top: `calc(${peerMedianY}% - 16px)` }}
            >
              peer median
            </div>
          </>
        ) : null}

        {/* Month bars */}
        {timeline.map((p, i) => {
          const left = ((i + 0.5) / timeline.length) * 100;
          const height = p.cited ? 24 : 4;
          return (
            <div
              key={p.month}
              className="absolute -translate-x-1/2"
              style={{
                left: `${left}%`,
                bottom: 0,
                width: 14,
                height,
                background: p.cited ? "var(--color-rust)" : "var(--color-paper-rule)",
                opacity: p.isCurrent ? 0.4 : 1,
              }}
            />
          );
        })}

        {/* Marker for last cited month */}
        {lastCited && lastCitedIdx >= 0 && (
          <div
            className="absolute bottom-0 -translate-x-1/2"
            style={{ left: `${((lastCitedIdx + 0.5) / timeline.length) * 100}%`, width: 1.5, height: 90, background: "var(--color-ink)" }}
          >
            <div className="absolute -left-[5px] -top-2.5 h-3 w-3 rounded-full border-2 border-paper-2 bg-rust" />
            <div className="absolute -left-9 -top-8 w-20 text-center font-[family-name:var(--font-mono)] text-[9.5px] leading-tight text-rust tracking-[0.04em]">
              {lastCitedLabel}
            </div>
          </div>
        )}
      </div>

      {/* Axis labels */}
      <div className="flex justify-between font-[family-name:var(--font-mono)] text-[10px] text-ink-3 tracking-[0.06em]">
        <span>{fmtAxis(firstMonth)}</span>
        <span>
          {isLastCurrent ? (
            <span className="italic opacity-70">as of {fmtAxis(lastMonth)}</span>
          ) : (
            fmtAxis(lastMonth)
          )}
        </span>
      </div>
    </div>
  );
}

// ─── Scope × Severity heatmap ──────────────────────────────────────────────

const SCOPES = ["isolated", "pattern", "widespread"] as const;
const SEV_ROWS = [4, 3, 2, 1] as const;
const SEV_LABELS: Record<number, string> = {
  4: "Sev 4 · IJ",
  3: "Sev 3",
  2: "Sev 2",
  1: "Sev 1",
};

function heatFill(count: number, sev: number): string {
  if (count === 0) return "#faf7f2";
  if (sev === 4) return count >= 2 ? "#8b3318" : "#b5532e";
  if (count >= 4) return "#cc7b5a";
  if (count >= 2) return "#dda89d";
  return "#eed6cf";
}

function cdpheCellCode(sev: number, scope: string): string {
  if (sev === 4) return "E";
  if (sev === 3 && scope === "isolated") return "C";
  if (sev === 3 && scope === "pattern") return "D";
  if (sev === 2 && scope === "pattern") return "B";
  if (sev === 1 && scope === "isolated") return "A";
  return "";
}

function cmsCellCode(sev: number, scope: string): string {
  const col = SCOPES.indexOf(scope as typeof SCOPES[number]);
  if (col === -1) return "";
  const codes: Record<number, string[]> = {
    1: ["A", "B", "C"],
    2: ["D", "E", "F"],
    3: ["G", "H", "I"],
    4: ["J", "K", "L"],
  };
  return codes[sev]?.[col] ?? "";
}

function ScopeSeverityGrid({
  grid,
  agencyShort,
  absenceLabel,
}: {
  grid: ScopeSeverityCell[];
  agencyShort: string;
  /** Null when this state has not published a citation count for the window. */
  absenceLabel: string | null;
}) {
  const lookup = new Map<string, ScopeSeverityCell>();
  for (const cell of grid) lookup.set(`${cell.sev}-${cell.scope}`, cell);

  const total = grid.reduce((s, c) => s + c.count, 0);

  return (
    <div className="border border-paper-rule bg-paper-2 p-7">
      <div className="mb-1 flex items-baseline justify-between">
        <h4 className="font-[family-name:var(--font-display)] text-[24px] font-normal m-0">Finding distribution</h4>
        <span className="font-[family-name:var(--font-mono)] text-[10px] text-ink-3">
          {total === 0 ? (absenceLabel ? "none" : "Not published") : `${total} total`} · 36 months
        </span>
      </div>
      <p className="mb-4 font-[family-name:var(--font-display)] text-[18px] italic text-ink-2">
        {agencyShort === "CDPHE"
          ? "CDPHE Level A–E"
          : "CMS scope and severity (A–L)"}
      </p>

      {total === 0 ? (
        absenceLabel ? (
          <div className="flex h-24 items-center justify-center font-[family-name:var(--font-mono)] text-[12px] text-ink-3">
            {absenceLabel}
          </div>
        ) : null
      ) : (
        <div className="grid" style={{ gridTemplateColumns: "62px repeat(3, 1fr)" }}>
          {/* Header row */}
          <div />
          {SCOPES.map((s) => (
            <div key={s} className="py-1 text-center font-[family-name:var(--font-mono)] text-[9px] uppercase tracking-wide text-ink-3">
              {s.charAt(0).toUpperCase() + s.slice(1)}
            </div>
          ))}

          {/* Data rows */}
          {SEV_ROWS.map((sev) => (
            <Fragment key={sev}>
              <div
                className={`flex items-center pr-2 text-right font-[family-name:var(--font-mono)] text-[9px] ${sev === 4 ? "font-semibold text-gold" : "text-ink-3"}`}
              >
                {SEV_LABELS[sev]}
              </div>
              {SCOPES.map((scope) => {
                const cell = lookup.get(`${sev}-${scope}`);
                const count = cell?.count ?? 0;
                const fill = heatFill(count, sev);
                const code =
                  agencyShort === "CDPHE"
                    ? cdpheCellCode(sev, scope)
                    : cmsCellCode(sev, scope);
                return (
                  <div
                    key={`${sev}-${scope}`}
                    className="relative m-0.5 flex min-h-[36px] items-center justify-center rounded-[3px] border"
                    style={{
                      background: fill,
                      borderColor: sev === 4 ? "#c8a26b" : "#e2e8f0",
                      borderWidth: sev === 4 ? 1.5 : 0.5,
                    }}
                  >
                    <span className="absolute left-1 top-1 font-[family-name:var(--font-mono)] text-[7px] text-ink-3/80">
                      {code}
                    </span>
                    {count > 0 && (
                      <span
                        className="font-semibold tabular-nums"
                        style={{ fontSize: 12, color: count >= 2 ? "#faf7f2" : "#1f1b16" }}
                      >
                        {count}
                      </span>
                    )}
                  </div>
                );
              })}
            </Fragment>
          ))}
        </div>
      )}
    </div>
  );
}

function recordDeck(profile: FacilityProfile): string {
  const { facility, totals, cfg } = profile;
  if (!hasAnyInspection(totals.inspectionRows)) return NO_INSPECTION_DATA_AVAILABLE;
  if (orHomeWithholdsCitationClaims({ state: facility.state_code })) return OR_COUNTS_WITHHELD_LONG;
  const phrase = citationRecordPhrase({
    stateCode: facility.state_code,
    regulatorAbbr: cfg.agencyShort,
    windowCount: totals.deficiencies,
    inspectionCount: totals.inspections,
    heldCount: totals.allTimeDeficiencies,
    olderCitation: totals.olderCitation,
    lastCitationDate: totals.lastCitationAllTime,
    earliestInspectionDate: totals.earliestInspectionDate,
  });
  if (
    phrase.includes("records we hold") ||
    phrase.startsWith("HHSC") ||
    phrase.startsWith("Texas Health")
  ) {
    return `${phrase}.`;
  }
  return `${phrase}. Each bar is a month with a citation.`;
}

// ─── Compact inspection list ────────────────────────────────────────────────

function CompactInspectionList({ profile }: { profile: FacilityProfile }) {
  const { inspections, deficienciesByInspection, cfg } = profile;

  const { shown: visible, older, count: olderCount } = listedOlderVisits(inspections);
  const row = (insp: (typeof inspections)[number]) => {
        const defs = deficienciesByInspection.get(insp.id) ?? [];
        const outcome = insp.raw_data?.outcome;
        const isSubGap =
          insp.is_complaint &&
          outcome === "Substantiated" &&
          defs.length === 0;
        const hasCitation = defs.length > 0 || isSubGap;

        const worstDef = defs.find((d) => d.class === "Type A") ?? defs[0] ?? null;
        const tag = worstDef ? cfg.formatSeverityTag(worstDef as Parameters<typeof cfg.formatSeverityTag>[0]) : null;
        const withheld = orHomeWithholdsCitationClaims({ state: profile.facility.state_code });
        const findingLabel = withheld
          ? orVisitStoredCountLine(insp.total_deficiency_count)
          : isSubGap
            ? "Citation on file"
            : defs.length === 0
              ? unfinishedInspectionSentence(profile.facility.state_code, insp)
                ? NOT_FINISHED_LABEL
                : visitAbsenceLabel(profile.facility.state_code)
              : tag
                ? `${tag.label} · ${defs.length}`
                : `${defs.length} finding${defs.length === 1 ? "" : "s"}`;

        return (
          <a
            key={insp.id}
            href="#full-record"
            className="grid items-center border-b border-paper-rule px-5 py-4 transition-colors hover:bg-paper last:border-b-0"
            style={{ gridTemplateColumns: "100px 1fr 100px 24px" }}
          >
            <span className="font-[family-name:var(--font-mono)] text-[11px] text-ink-2 tracking-[0.06em]">
              {formatInspectionListDate(insp.inspection_date, insp.datePrecision)}
            </span>
            <div>
              <div className="font-[family-name:var(--font-display)] text-[18px] tracking-[-0.005em]">
                {visitKindLabel(insp)}
              </div>
              <div className="mt-0.5 font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.06em] text-ink-3">
                {insp.is_complaint && outcome ? `${outcome}` : agencyLabelForInspection(insp, cfg).short}
              </div>
            </div>
            <div
              className={`text-right font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.1em] ${
                hasCitation ? "font-semibold text-rust" : "text-ink-3"
              }`}
            >
              {findingLabel}
            </div>
            <span className="text-right text-ink-3">→</span>
          </a>
        );
  };
  return (
    <div className="border border-paper-rule bg-paper-2">
      {visible.map(row)}
      <OlderVisits count={olderCount}>{older.map(row)}</OlderVisits>
    </div>
  );
}

// ─── Main section ───────────────────────────────────────────────────────────

export function FacilityRecord({ profile }: { profile: FacilityProfile }) {
  if (profile.degraded) {
    return (
      <section id="record" className="scroll-mt-36 md:scroll-mt-28 border-b border-paper-rule py-16">
        <div className="mx-auto max-w-[1280px] px-4 md:px-8">
          <SectionHead
            label="The Record"
            title="Reviews & inspection record"
            deck={INSPECTION_RECORDS_UNAVAILABLE}
          />
        </div>
      </section>
    );
  }
  const { timeline, scopeSeverityGrid, totals, cfg } = profile;
  const showSeverityGrid =
    cfg.scopeSeverityScale != null && profile.snapshot?.severity_measured !== false;
  const draftMemoryCare =
    profile.facility.serves_memory_care === true || profile.memoryCareBasis.kind === "memory-care";

  return (
    <section id="record" className="scroll-mt-36 md:scroll-mt-28 border-b border-paper-rule py-16">
      <div className="mx-auto max-w-[1280px] px-4 md:px-8">
        <SectionHead
          label="The Record"
          title="Reviews & inspection record"
          deck={
            !hasAnyInspection(totals.inspectionRows)
              ? NO_INSPECTION_DATA_AVAILABLE
              : texasRecentResultsUnpublished(
              profile.facility.state_code,
              totals.inspections,
              totals.deficiencies,
            ) ? (
              <>
                {TEXAS_RECENT_RESULTS}{" "}
                {texasRegulatorRecordUrl() ? (
                  <a href={texasRegulatorRecordUrl()!} target="_blank" rel="noopener noreferrer" className="underline underline-offset-2">
                    Texas HHS record
                  </a>
                ) : null}
              </>
            ) : profile.facility.state_code === "TX" && totals.deficiencies === 0
                ? "HHSC has not published a citation count for this home in the last 3 years."
                : recordDeck(profile)
          }
        />

        {!hasAnyInspection(totals.inspectionRows) ? null : (
        <>
        {OR_PEER_COMPARISON_HIDDEN && isOregon(profile.facility.state_code) ? (
          <p className="border border-paper-rule bg-paper-2 p-8 font-[family-name:var(--font-sans)] text-[15px] leading-relaxed text-ink-2">
            {OR_COUNTS_WITHHELD_LONG}
          </p>
        ) : (
        <div className={showSeverityGrid ? "grid gap-7 md:grid-cols-[1.6fr_1fr]" : ""}>
          <div className="border border-paper-rule bg-paper-2 p-8">
            <TimelineRail
              timeline={timeline}
              windowMonths={cfg.timelineWindowMonths}
              citationAbsence={timelineAbsenceLabel(profile.facility.state_code)}
              draftLegend={
                profile.draftCohorts
                  ? draftChartMedianLabel({
                      unit: "weighted-citations-per-bed",
                      stateName: profile.state.name,
                      servesMemoryCare: draftMemoryCare,
                      n: draftMemoryCare
                        ? profile.draftCohorts.memoryCareN
                        : profile.draftCohorts.overallN,
                      median: draftMemoryCare
                        ? profile.draftCohorts.memoryCareMedian
                        : profile.draftCohorts.overallMedian,
                    })
                  : undefined
              }
            />
          </div>
          {showSeverityGrid && (
            <ScopeSeverityGrid
              grid={scopeSeverityGrid}
              agencyShort={cfg.agencyShort}
              absenceLabel={scopeGridAbsenceLabel(profile.facility.state_code)}
            />
          )}
        </div>
        )}

        {/* Full-width inspection list below */}
        <div className="mt-7">
          <CompactInspectionList profile={profile} />
          {profile.olderWindowVisits > 0 ? (
            <p className="mt-4 font-[family-name:var(--font-mono)] text-[12px] text-ink-3">
              <a
                href={`/${profile.state.slug}/${profile.facility.city_slug}/${profile.facility.slug}/inspections`}
                className="border-b border-rust pb-px text-rust"
              >
                {profile.olderWindowVisits} older visits in the last 3 years are on the inspection history page
              </a>
            </p>
          ) : null}
        </div>

        <div className="mt-4 flex justify-end">
          <a href="#full-record" className="border-b border-rust pb-px font-[family-name:var(--font-mono)] text-[11.5px] uppercase tracking-[0.06em] text-rust">
            View raw inspection records →
          </a>
        </div>
        </>
        )}
        <OrViolationsList
          rows={profile.orViolations ?? []}
          unavailable={profile.orReportsUnavailable}
        />
        <OrRegulatoryActionsList
          rows={profile.orRegulatoryActions ?? []}
          unavailable={profile.orReportsUnavailable}
        />
      </div>
    </section>
  );
}
