import Link from "next/link";
import { prefixedRuleCode } from "@/lib/facility/citationTextKind";
import type { FacilityProfile, DeficiencyRow } from "@/lib/facility/loadFacilityProfile";
import type { CareCategory, Deficiency } from "@/lib/types";
import {
  regulatorLicensePageFor,
  regulatorLicensePageLabel,
} from "@/lib/seo/schema";
import {
  REGULATOR_ABBR,
  buildFacilityDirectAnswer,
  buildFacilityRecordSentence,
  buildFacilitySnippet,
} from "@/lib/seo/meta";
import { facilityAliases, facilityDisplayName } from "@/lib/facility/aliases";
import { formatFacilityName } from "@/lib/facility/displayName";
import { displayCityName, displayStreetAddress } from "@/lib/resolveListingRegion";
import { licensedCity } from "@/lib/facility/licensedCity";
import { dshsFormsUrl } from "@/lib/facility/complianceFlag";
import { displayWaLicense, priorWaDshsFormsUrl, priorWaLicenseFromSlug } from "@/lib/facility/waPriorLicense";
import { agencyLabelForInspection } from "@/lib/states/profileConfig";
import {
  caTypeDistributionSentence,
  selectMostRecentSevereFinding,
} from "@/lib/facility/citationWindow";
import { orHomeWithholdsCitationClaims } from "@/lib/facility/orHold";
import { parsePhone } from "@/lib/facility/phone";
import { linkableFacilityUrl } from "@/lib/facility/aggregatorLink";
import { regulatorPublishesSeverityScale } from "@/lib/states/severityScale";
import {
  TEXAS_RECENT_RESULTS,
  texasRecentResultsUnpublished,
  texasRegulatorRecordUrl,
} from "@/lib/facility/texasRecord";
import { todayIsoDate } from "@/lib/data/inspectionDates";
import { WaMcSignalBadges } from "./WaMcSignalBadges";
import { OrMcSignalBadges } from "./OrMcSignalBadges";
import { FacilityMemoryCareBasis } from "./FacilityMemoryCareBasis";
import { basisLineVisible } from "@/lib/facility/memoryCareBasis";
import { isNursingHome } from "@/lib/facility/productionAllowList";
import { AzMemoryCareBadges } from "./AzMemoryCareBadges";
import { azMcProgram } from "@/lib/facility/azMcProgram";
import { formatRecordDate } from "@/lib/format/formatRecordDate";
import {
  citationRecordPhrase,
  emptyWindowSummary,
  facilityPageNoun,
  NO_INSPECTION_DATA_AVAILABLE,
  snapshotSeverityForCopyFromSnapshot,
  visitAbsenceLabel,
  nonTexasRecordsHeld,
  weightedCitationsPerBedPhrase,
} from "@/lib/facility/pageCopy";
import { hasAnyInspection } from "@/lib/facility/inspectionPresence";
import { INSPECTION_RECORDS_UNAVAILABLE } from "@/lib/facility/recordAvailability";
import { listLicenseLabel } from "@/lib/city-hub/licenseLabel";
import { azDirectedCareLicense } from "@/lib/facility/azDirectedCare";
import { FacilityPhotoGrid } from "./FacilityPhotoGrid";
import { formatLicenseStatus } from "@/lib/facility/licenseStatus";
import { OfferTriggerButton } from "@/components/facility/offer/FacilityOfferProvider";
import { FacilityShareButton } from "./FacilityShareButton";
import {
  CA_ALW_BADGE_LABEL,
  CA_ALW_SOURCE_URL,
  caAlwBadgeTitle,
  caAlwListed,
} from "@/lib/facility/caAlw";
import { evidenceLabelText } from "@/lib/quality/gate";
import { EvidenceLabel } from "./EvidenceLabel";
import { InspectionSummary } from "./InspectionSummary";
import { unfinishedInspectionSentence } from "@/lib/facility/unfinishedInspection";
import { lastInspectionKindNote } from "@/lib/facility/visitLabel";
import { ClosedSuccessorLink } from "./PreviousFacilityInspections";
import { linksToFullReports } from "./inspectionBlocks";

const SHORT_CATEGORY_LABEL: Record<CareCategory, string> = {
  rcfe_memory_care: "RCFE · Memory Care",
  rcfe_general: "RCFE",
  alf_memory_care: "ALF · Memory Care",
  alf_general: "ALF",
  snf_general: "SNF",
  snf_dementia_scu: "SNF · Dementia SCU",
  ccrc: "CCRC",
  unknown: "Care Facility",
};

const MC_CATEGORIES: CareCategory[] = [
  "rcfe_memory_care",
  "alf_memory_care",
  "snf_dementia_scu",
];

function formatAddr(facility: FacilityProfile["facility"]): {
  line: string;
  neighborhood: string | null;
} {
  const stateCode = (facility.state_code ?? "").toUpperCase();
  const { locality, neighborhood } = licensedCity(facility);
  const cityZip = [locality, facility.zip].filter(Boolean).join(`, ${stateCode} `);
  return {
    line: [displayStreetAddress(facility.street), cityZip].filter(Boolean).join(" · "),
    neighborhood,
  };
}

function websiteHref(raw: string): string {
  const trimmed = raw.trim();
  if (/^https?:\/\//i.test(trimmed)) return trimmed;
  return `https://${trimmed}`;
}

function WaPreviousLicenseLink({
  slug,
  licenseNumber,
  waFacilityType,
  className,
}: {
  slug: string;
  licenseNumber: string | null;
  waFacilityType: string | null | undefined;
  className: string;
}) {
  const prior = priorWaLicenseFromSlug(slug, licenseNumber);
  const href = priorWaDshsFormsUrl(slug, licenseNumber, waFacilityType);
  if (!prior || !href) return null;
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className={className}
    >
      Previous license {displayWaLicense(prior)}
    </a>
  );
}

/** Rule-code chip on the hero's severe-finding line. Empty while Oregon text is not loaded. */
export function severeFindingRuleCode(
  stateCode: string,
  citationPrefix: string,
  code: string | null | undefined,
): string {
  if (!code || orHomeWithholdsCitationClaims({ state: stateCode })) return "";
  return ` · ${prefixedRuleCode(citationPrefix, code)}`;
}

/**
 * Suffix on the last-visit line. A zero is " · no findings" only where the
 * state has published that window. Texas has not, so the suffix is omitted
 * rather than read as a clean visit. A visit that the inspector did not finish
 * says so.
 */
export function lastVisitFindingSuffix(
  stateCode: string,
  degraded: boolean,
  cited: boolean | null,
  unfinished = false,
): string {
  if (degraded || cited == null) return "";
  if (orHomeWithholdsCitationClaims({ state: stateCode })) return "";
  if (cited) return " · cited";
  if (unfinished) return " · inspection not finished";
  const absence = visitAbsenceLabel(stateCode);
  if (!absence) return "";
  return ` · ${absence.charAt(0).toLowerCase()}${absence.slice(1)}`;
}

function recordsHeldFor(profile: FacilityProfile) {
  if (!profile.gateInspections) return undefined;
  return nonTexasRecordsHeld({
    stateCode: profile.facility.state_code,
    windowInspectionCount: profile.totals.inspections,
    windowComplaintCount: profile.facility.state_code === "WA" ? profile.windowComplaints : 0,
    hiddenOlderCount: profile.hiddenOlderCount ?? 0,
    lightDates: profile.gateInspections.map((row) => row.date),
  });
}

function VerdictCard({ profile }: { profile: FacilityProfile }) {
  const { facility, totals, photoUrls, photoSources, snapshot, deficienciesByInspection, inspections, cfg } = profile;
  const recordsHeld = recordsHeldFor(profile);
  const hasGrid = photoUrls.length >= 4;
  const suggestSubject = encodeURIComponent(`Photo submission: ${facility.name}`);
  const suggestBody = encodeURIComponent(
    `Hi,\n\nI'd like to submit a photo for ${facility.name}.\n\nPlease attach the photo to this email.\n\nThank you.`,
  );
  const suggestHref = `mailto:hello@starlynncare.com?subject=${suggestSubject}&body=${suggestBody}`;

  // Severity callout — sourced from the same snapshot metric the Peer
  // Comparison section uses (severity.value = weighted citations PER BED,
  // over the inspection window, vs. a size-matched peer group). This
  // normalizes for facility size: a 120-bed and a 20-bed facility are
  // compared per bed against peers in the same bed band, so the multiple is
  // apples-to-apples rather than penalizing larger facilities for raw volume.
  const noInspectionData = !hasAnyInspection(profile.totals.inspectionRows);
  const supportedSeverity = snapshotSeverityForCopyFromSnapshot(snapshot, {
    beds: facility.beds,
    noInspectionData,
    draft: Boolean(profile.draftCohorts),
  });
  const peerPhrase = noInspectionData
    ? null
    : profile.draftCohorts
    ? profile.draftCohorts.peerSentence
    : weightedCitationsPerBedPhrase({
        value: supportedSeverity.value,
        peerMedian: supportedSeverity.peerMedian,
        agencyShort: cfg.agencyShort,
        windowMonths: cfg.inspectionWindowMonths,
        bedsKnown: facility.beds != null,
      });

  // Most recent severe finding within 90 days. California uses Type A only.
  const recentSevere = regulatorPublishesSeverityScale(
    facility.state_code,
    cfg.scopeSeverityScale,
  )
    ? selectMostRecentSevereFinding({
        stateCode: facility.state_code,
        scope: cfg.scopeSeverityScale,
        inspections: profile.recordInspections,
        deficienciesByInspection,
        today: todayIsoDate(),
      })
    : null;
  const recentSevereFinding: { date: string; def: DeficiencyRow; tag: { label: string; tone: string } | null } | null =
    recentSevere
      ? {
          date: recentSevere.date,
          def: recentSevere.deficiency,
          tag: cfg.formatSeverityTag(recentSevere.deficiency as unknown as Deficiency),
        }
      : null;

  const copy: string = (() => {
    const beds = facility.beds ? `A ${facility.beds}-bed` : "A";
    if (profile.degraded) {
      const lic =
        facility.state_code === "CO"
          ? facility.co_care_setting === "NH"
            ? "CMS nursing home"
            : "CDPHE assisted living residence"
          : (SHORT_CATEGORY_LABEL[facility.care_category] ?? "care facility");
      return `${beds} ${lic}. ${INSPECTION_RECORDS_UNAVAILABLE}`;
    }
    const licType =
      facility.state_code === "CO"
        ? facility.co_care_setting === "NH"
          ? "CMS nursing home"
          : "CDPHE assisted living residence"
        : (SHORT_CATEGORY_LABEL[facility.care_category] ?? "care facility");
    if (!hasAnyInspection(totals.inspectionRows)) {
      return `${beds} ${licType}. ${NO_INSPECTION_DATA_AVAILABLE}.`;
    }
    if (texasRecentResultsUnpublished(facility.state_code, totals.inspections, totals.deficiencies)) {
      return `${beds} ${licType}. ${TEXAS_RECENT_RESULTS}`;
    }
    if (recordsHeld === "older") {
      const when = profile.latestInspection
        ? formatRecordDate(profile.latestInspection.date, profile.latestInspection.precision)
        : null;
      return `${beds} ${licType}. ${emptyWindowSummary(when, facility.state_code)}`;
    }
    if (facility.state_code === "TX" && totals.deficiencies === 0) {
      return `${beds} ${licType}. HHSC has not published a citation count for this home in the last 3 years.`;
    }
    const citLabel = citationRecordPhrase({
      stateCode: facility.state_code,
      regulatorAbbr: cfg.agencyShort,
      windowCount: totals.deficiencies,
      inspectionCount: totals.inspections,
      heldCount: totals.allTimeDeficiencies,
      olderCitation: totals.olderCitation,
      lastCitationDate: totals.lastCitationAllTime,
      earliestInspectionDate: totals.earliestInspectionDate,
    });
    return `${beds} ${licType}. ${citLabel}.`;
  })();

  const lastVisit = profile.latestInspection;
  const complaintLabel =
    facility.state_code === "WA" && profile.latestComplaint
      ? formatRecordDate(profile.latestComplaint.date, profile.latestComplaint.precision)
      : null;
  const lastInsp = inspections[0] ?? null;
  // Do not fall back to the newest window row. On a Washington page that row
  // can be a complaint, and the complaint is printed on its own line.
  const lastInspFormatted = lastVisit
    ? formatRecordDate(lastVisit.date, lastVisit.precision)
    : null;
  const lastInspUnfinished = lastInsp != null && unfinishedInspectionSentence(facility.state_code, lastInsp) !== null;
  const lastInspCited =
    lastVisit && lastInsp && lastVisit.date === lastInsp.inspection_date
      ? (lastInsp.total_deficiency_count ?? 0) > 0
      : null;

  return (
    <div className="fp-verdict relative overflow-hidden rounded-[22px] bg-ink text-paper shadow-[var(--shadow-feature)]">
      {/* ── Photo grid (full-width when 4+, otherwise compact) ── */}
      {hasGrid ? (
        <FacilityPhotoGrid
          photoUrls={photoUrls}
          photoSources={photoSources}
          facilityName={facilityDisplayName(facility)}
        />
      ) : null}

      <div className={hasGrid ? "p-7" : "p-7"}>
        <div className="mb-3.5 flex items-center gap-2 font-[family-name:var(--font-sans)] text-[11px] font-semibold uppercase tracking-[0.14em] text-gold">
          <span className="inline-block h-1.5 w-1.5 rounded-full bg-gold" />
          Facility · {displayCityName(facility.city, facility.city_slug) || profile.state.name}
        </div>

        {/* When < 4 photos: compact side-by-side with single photo */}
        {!hasGrid ? (
          <div className="grid gap-5" style={{ gridTemplateColumns: "110px 1fr" }}>
            <div className="flex flex-col gap-1.5">
              <FacilityPhotoGrid
                photoUrls={photoUrls}
                photoSources={photoSources}
                facilityName={facilityDisplayName(facility)}
              />
              <div className="font-[family-name:var(--font-mono)] text-[10px] leading-tight opacity-50">
                <a
                  href={suggestHref}
                  className="block text-paper/70 hover:opacity-100 transition-opacity whitespace-nowrap"
                >
                  operator? submit a photo →
                </a>
              </div>
            </div>
            <div className="font-[family-name:var(--font-display)] text-[22px] leading-[1.2] tracking-[-0.005em] text-gold-soft [&_em]:italic [&_em]:text-white">
              <span dangerouslySetInnerHTML={{ __html: copy.replace(/(no citations|citations|citation)/gi, "<em>$1</em>") }} />
            </div>
          </div>
        ) : (
          /* When 4+ photos: full-width copy below the grid */
          <div className="font-[family-name:var(--font-display)] text-[22px] leading-[1.2] tracking-[-0.005em] text-gold-soft [&_em]:italic [&_em]:text-white">
            <span dangerouslySetInnerHTML={{ __html: copy.replace(/(no citations|citations|citation)/gi, "<em>$1</em>") }} />
          </div>
        )}

        {/* Severity callout — per-bed weighted citations vs. size-matched peers */}
        {peerPhrase && recordsHeld !== "older" ? (
          <div className="hidden md:block mt-4 border-t border-white/15 pt-3.5">
            <div className="font-[family-name:var(--font-mono)] text-[10px] uppercase tracking-[0.16em] text-gold/70 mb-0.5">
              Citation severity vs. similar-size peers
            </div>
            <div className="font-[family-name:var(--font-display)] text-[15px] leading-snug text-white">
              {peerPhrase}
            </div>
            <Link
              href="/methodology#metrics-heading"
              className="mt-1.5 inline-block font-[family-name:var(--font-mono)] text-[9.5px] uppercase tracking-[0.12em] text-gold/60 underline underline-offset-4 decoration-gold/30 hover:text-gold hover:decoration-gold transition-colors"
            >
              How severity is scored →
            </Link>
          </div>
        ) : null}

        {complaintLabel ? (
          <div className="hidden md:flex mt-5 justify-between border-t border-white/15 pt-3.5 font-[family-name:var(--font-mono)] text-[10.5px] tracking-[0.06em]">
            <span className="flex flex-col gap-1">
              {recentSevereFinding ? (
                <span className="text-rust">
                  Most recent severe finding ·{" "}
                  {new Date(recentSevereFinding.date + "T12:00:00").toLocaleString("en-US", { month: "short", year: "numeric", timeZone: "UTC" })}
                  {severeFindingRuleCode(facility.state_code, cfg.citationPrefix, recentSevereFinding.def.code)}
                  {recentSevereFinding.tag && !orHomeWithholdsCitationClaims({ state: facility.state_code })
                    ? ` · ${recentSevereFinding.tag.label}`
                    : ""}
                </span>
              ) : lastInspFormatted ? (
                <span className="text-white/60">
                  Last inspection · {lastInspFormatted}
                  {lastVisitFindingSuffix(facility.state_code, profile.degraded, lastInspCited, lastInspUnfinished)}
                </span>
              ) : null}
              <span className="text-white/60">Last complaint investigation · {complaintLabel}</span>
            </span>
            <span className="text-white/60">Source · {lastInsp ? agencyLabelForInspection(lastInsp, cfg).short : cfg.agencyShort}</span>
          </div>
        ) : lastInspFormatted ? (
          <div className="hidden md:flex mt-5 justify-between border-t border-white/15 pt-3.5 font-[family-name:var(--font-mono)] text-[10.5px] tracking-[0.06em]">
            {recentSevereFinding ? (
              <span className="text-rust">
                Most recent severe finding ·{" "}
                {new Date(recentSevereFinding.date + "T12:00:00").toLocaleString("en-US", { month: "short", year: "numeric", timeZone: "UTC" })}
                {severeFindingRuleCode(facility.state_code, cfg.citationPrefix, recentSevereFinding.def.code)}
                {recentSevereFinding.tag && !orHomeWithholdsCitationClaims({ state: facility.state_code })
                  ? ` · ${recentSevereFinding.tag.label}`
                  : ""}
              </span>
            ) : (
              <span className="text-white/60">
                Last inspection · {lastInspFormatted}
                {lastInspectionKindNote(
                  lastVisit?.kindLabel,
                  Boolean(lastVisit?.isComplaint || lastInsp?.is_complaint),
                )}
                {lastVisitFindingSuffix(facility.state_code, profile.degraded, lastInspCited, lastInspUnfinished)}
              </span>
            )}
            <span className="text-white/60">Source · {lastInsp ? agencyLabelForInspection(lastInsp, cfg).short : cfg.agencyShort}</span>
          </div>
        ) : null}
      </div>
    </div>
  );
}

const recordLinkClass =
  "font-[family-name:var(--font-sans)] text-[14px] font-semibold text-teal underline underline-offset-4";

/**
 * Next-step links under the hero. A known empty file has no record to open.
 * "Full citation reports" also needs `linksToReports` (see `linksToFullReports`).
 */
export function FacilityNextSteps({
  inspectionRows,
  linksToReports,
  inspectionsHref,
  cityHref,
  cityName,
}: {
  inspectionRows: number | null;
  linksToReports: boolean;
  inspectionsHref: string;
  cityHref: string;
  cityName: string;
}) {
  const hideMissingRecord = inspectionRows != null && !hasAnyInspection(inspectionRows);
  return (
    <nav aria-label="Next steps" className="mt-4 flex flex-wrap gap-x-5 gap-y-2">
      {hideMissingRecord ? null : (
        <a href="#record" className={recordLinkClass}>
          View inspection record
        </a>
      )}
      {hideMissingRecord || !linksToReports ? null : (
        <Link href={inspectionsHref} className={recordLinkClass}>
          Full citation reports
        </Link>
      )}
      <Link href={cityHref} className={recordLinkClass}>
        Compare homes in {cityName}
      </Link>
    </nav>
  );
}

/** The hero's "Get the full record" button. Hidden when no inspection row exists. */
export function FacilityRecordOfferButton({
  inspectionRows,
}: {
  inspectionRows: number | null;
}) {
  if (inspectionRows != null && !hasAnyInspection(inspectionRows)) return null;
  return <OfferTriggerButton />;
}

export function FacilityHero({ profile }: { profile: FacilityProfile }) {
  const { facility, state } = profile;
  const nursingHome = isNursingHome({
    id: facility.id,
    stateCode: facility.state_code,
    name: facility.name,
    licenseType: facility.license_type,
    facilityType: facility.facility_type,
    orFacilityType: facility.or_facility_type,
    waFacilityType: facility.wa_facility_type,
    moLevelOfCare: facility.mo_level_of_care,
  });
  const isMc = !nursingHome && (MC_CATEGORIES.includes(facility.care_category) || facility.serves_memory_care);
  const addr = formatAddr(facility);
  const website = linkableFacilityUrl(facility.website);
  const phone = parsePhone(facility.phone);
  const legalName = formatFacilityName(facility.name);
  const displayName = facilityDisplayName(facility);
  const aliases = facilityAliases(facility);
  const cityName = displayCityName(facility.city, facility.city_slug) || state.name;

  // Editorial prose summary — mirrors the meta description so Google has a
  // human-readable narrative line to lift even when it overrides our meta.
  // Same date as the "Last inspection" header: inspections rows plus, for WA,
  // the latest posted PDF month.
  const lastVisit = profile.latestInspection;
  const lastInspectedLabel = lastVisit
    ? formatRecordDate(lastVisit.date, lastVisit.precision)
    : null;
  const lastInspectionDate = lastVisit?.date ?? null;
  const lastComplaintInvestigated =
    facility.state_code === "WA" && profile.latestComplaint
      ? formatRecordDate(profile.latestComplaint.date, profile.latestComplaint.precision)
      : null;
  const checkedOn = facility.state_records_checked_at?.slice(0, 10) ?? null;
  const noInspectionData = !hasAnyInspection(profile.totals.inspectionRows);
  const noReportsPosted =
    !noInspectionData &&
    facility.state_code === "WA" &&
    checkedOn != null &&
    profile.totals.inspections === 0 &&
    profile.totals.deficiencies === 0 &&
    !profile.latestVisit &&
    !profile.complianceFlag;
  const formsUrl = noReportsPosted
    ? dshsFormsUrl(facility.license_number, facility.wa_facility_type)
    : null;
  const heroSeverity = snapshotSeverityForCopyFromSnapshot(profile.snapshot, {
    beds: facility.beds,
    noInspectionData,
    draft: Boolean(profile.draftCohorts),
  });
  const severityValue = heroSeverity.value;
  const severityPeerMedian = heroSeverity.peerMedian;
  const draftPeerSentence = noInspectionData ? null : profile.draftCohorts?.peerSentence ?? null;
  const heroPeerPhrase = weightedCitationsPerBedPhrase({
    value: severityValue,
    peerMedian: severityPeerMedian,
    agencyShort: profile.cfg.agencyShort,
    windowMonths: profile.cfg.inspectionWindowMonths,
    bedsKnown: facility.beds != null,
  });
  const recordsHeld = recordsHeldFor(profile);
  const citationArgs = {
    heldCount: profile.totals.allTimeDeficiencies,
    olderCitation: profile.totals.olderCitation,
    lastCitationDate: profile.totals.lastCitationAllTime,
    earliestInspectionDate: profile.totals.earliestInspectionDate,
    inspectionRows: profile.totals.inspectionRows,
  };
  const recordSentence = noReportsPosted
    ? null
    : buildFacilityRecordSentence({
        citationCount: profile.totals.deficiencies,
        inspectionCount: profile.totals.inspections,
        lastInspected: lastInspectedLabel,
        regulatorAbbr: profile.cfg.agencyShort,
        licenseNumber: facility.license_number,
        stateCode: facility.state_code,
        ...citationArgs,
        recordsHeld,
      });
  const snippet = noReportsPosted
    ? `${displayName} has no DSHS reports posted as of ${checkedOn}.`
    : profile.totals.inspections < 1
      ? null
      : buildFacilitySnippet({
        facilityName: displayName,
        stateName: state.name,
        stateCode: state.code,
        percentile: null,
        citationCount: profile.totals.deficiencies,
        inspectionCount: profile.totals.inspections,
        lastInspectionDate,
        lastInspected: lastInspectedLabel,
        variant: "prose",
        regulatorAbbr: profile.cfg.agencyShort,
        severityValue,
        severityPeerMedian,
        peerSentence: draftPeerSentence,
        windowMonths: profile.cfg.inspectionWindowMonths,
        ...citationArgs,
      });
  const azDirected = azDirectedCareLicense(facility.az_license_level);
  const azLicenseLabel =
    facility.state_code === "AZ"
      ? listLicenseLabel({
          stateCode: "AZ",
          care_category: facility.care_category,
          license_type: facility.license_type,
          az_license_level: facility.az_license_level,
        })
      : null;
  const azNoun = azDirected
    ? "Directed Care licensed home"
    : azLicenseLabel
      ? /home$/i.test(azLicenseLabel)
        ? azLicenseLabel
        : `${azLicenseLabel} home`
      : undefined;
  const directAnswer = noReportsPosted
    ? null
    : buildFacilityDirectAnswer({
        name: displayName,
        city: cityName,
        stateName: state.name,
        stateCode: state.code,
        regulatorAbbr: profile.cfg.agencyShort ?? REGULATOR_ABBR[state.code] ?? "state",
        licenseNumber: facility.license_number,
        inspectionCount: profile.totals.inspections,
        citationCount: profile.totals.deficiencies,
        lastInspected: lastInspectedLabel,
        beds: facility.beds,
        azLicenseLevel: facility.az_license_level,
        basisRecorded: nursingHome ? false : profile.memoryCareBasis.recorded,
        facilityNoun: nursingHome
          ? "licensed nursing home"
          : facility.state_code === "AZ"
            ? azNoun
            : facilityPageNoun({
                stateCode: state.code,
                basisRecorded: profile.memoryCareBasis.recorded,
                licenseType: facility.license_type,
              }),
        ...citationArgs,
        recordsHeld,
      });

  return (
    <section className="fp-hero border-b border-clearing-rule px-4 py-9 sm:px-6 md:px-[60px] md:py-14">
      <div className="mx-auto max-w-[1280px]">
        {/* Eyebrow */}
        <div className="mb-3.5">
          <span className="clearing-chip">
            {state.name} · {displayCityName(facility.city, facility.city_slug)}
          </span>
        </div>

        {/* Hero grid */}
        <div className="grid items-end gap-8 md:grid-cols-[1.5fr_1fr] md:gap-16">
          {/* Left */}
          <div>
            <h1 className="m-0 font-[family-name:var(--font-display)] text-[clamp(36px,5.5vw,72px)] font-normal leading-[0.95] tracking-[-0.025em] text-ink">
              {displayName}
            </h1>
            {legalName !== displayName ? (
              <p className="mt-3 font-[family-name:var(--font-sans)] text-[15px] leading-snug text-ink-3">
                Licensed as {legalName}
              </p>
            ) : null}
            <InspectionSummary
              lastInspected={profile.degraded ? null : lastInspectedLabel}
              inspectionCount={profile.totals.inspections}
              citationCount={profile.totals.deficiencies}
              citationsWithheld={profile.orCitationClaimsWithheld}
              recordsUnavailable={profile.degraded}
              noInspectionData={noInspectionData}
              complaintCount={facility.state_code === "WA" ? profile.windowComplaints : 0}
              lastComplaintInvestigated={lastComplaintInvestigated}
              distribution={
                facility.state_code === "CA"
                  ? caTypeDistributionSentence(profile.totals.typeA, profile.totals.typeB, profile.totals.other) || null
                  : null
              }
              texasRecordUrl={
                texasRecentResultsUnpublished(
                  facility.state_code,
                  profile.totals.inspections,
                  profile.totals.deficiencies,
                )
                  ? texasRegulatorRecordUrl()
                  : undefined
              }
              zeroCitationNote={
                facility.state_code === "TX" &&
                profile.totals.deficiencies === 0 &&
                profile.totals.inspections > 0
                  ? "HHSC has not published a citation count for this home in the last 3 years."
                  : null
              }
              combinedNote={profile.combinedVisitNote}
              recordsHeld={recordsHeld}
            />
            {profile.waMcSignals ? <WaMcSignalBadges signals={profile.waMcSignals} /> : null}
            {profile.orMcSignals ? <OrMcSignalBadges signals={profile.orMcSignals} /> : null}
            {facility.state_code === "AZ" ? (
              <AzMemoryCareBadges
                program={azMcProgram(facility)}
                regulatorShort={profile.memoryCareBasis.regulatorShort}
                regulatorUrl={profile.memoryCareBasis.sourceUrl}
                directedCare={azDirected}
              />
            ) : null}
            <EvidenceLabel
              label={evidenceLabelText(facility, profile.memoryCareBasis.regulator)}
            />
            {aliases.aliases.length > 0 ? (
              <p className="mt-1 font-[family-name:var(--font-sans)] text-[14px] leading-snug text-ink-3">
                Also listed as {aliases.aliases.map((alias) => formatFacilityName(alias)).join(", ")}
              </p>
            ) : null}

            {/* 40–60 word answer for facility-name / inspection queries. */}
            {directAnswer && (
              <p className="mt-5 max-w-[58ch] font-[family-name:var(--font-sans)] text-[17px] leading-[1.55] text-ink-2 sm:text-[18px]">
                {directAnswer}
              </p>
            )}
            <FacilityNextSteps
              inspectionRows={profile.totals.inspectionRows}
              linksToReports={linksToFullReports(profile)}
              inspectionsHref={`/${state.slug}/${facility.city_slug}/${facility.slug}/inspections`}
              cityHref={`/${state.slug}/${facility.city_slug}`}
              cityName={cityName}
            />

            {/* Editorial summary — same data points as the meta snippet so
                Google has narrative prose above-the-fold to lift. */}
            {!directAnswer && recordSentence && (
              <p className="mt-5 max-w-[58ch] font-[family-name:var(--font-sans)] text-[17px] leading-[1.55] text-ink-2 sm:text-[18px]">
                {recordSentence}
              </p>
            )}
            {snippet && (
              <p className={`max-w-[58ch] font-[family-name:var(--font-sans)] text-[17px] leading-[1.55] text-ink-2 sm:text-[18px] ${directAnswer || recordSentence ? "mt-3" : "mt-5"}`}>
                {snippet}{" "}
                {formsUrl ? (
                  <>
                    <a href={formsUrl} className="underline" rel="noopener noreferrer">
                      DSHS record
                    </a>
                    <WaPreviousLicenseLink
                      slug={facility.slug}
                      licenseNumber={facility.license_number}
                      waFacilityType={facility.wa_facility_type}
                      className="ml-2 underline"
                    />
                  </>
                ) : null}
              </p>
            )}

            {/* Tags */}
            <div className="mt-4 flex flex-wrap gap-2">
              <span className="fp-tag rounded-full bg-clearing-chip px-3 py-[5px] font-[family-name:var(--font-sans)] text-[12px] font-semibold text-teal">
                {listLicenseLabel({
                  stateCode: facility.state_code,
                  care_category: facility.care_category,
                  license_type: facility.license_type,
                  mo_level_of_care: facility.mo_level_of_care,
                  mn_dementia_care_licensed: facility.mn_dementia_care_licensed,
                  az_license_level: facility.az_license_level,
                })}
              </span>
              {facility.state_code === "CO" && (
                <span className="fp-tag rounded-full bg-clearing-chip px-3 py-[5px] font-[family-name:var(--font-sans)] text-[12px] font-semibold text-teal">
                  {facility.co_care_setting === "NH" ? "CMS" : "CDPHE"}
                </span>
              )}
              {nursingHome && (
                <span className="fp-tag rounded-full bg-ink px-3 py-[5px] font-[family-name:var(--font-sans)] text-[12px] font-semibold text-gold-soft">
                  Nursing home
                </span>
              )}
              {facility.beds && (
                <span className="fp-tag rounded-full bg-ink px-3 py-[5px] font-[family-name:var(--font-sans)] text-[12px] font-semibold text-gold-soft">
                  {facility.beds} beds
                </span>
              )}
              {azDirected && (
                <span className="fp-tag rounded-full border border-paper-rule bg-paper-2 px-3 py-[5px] font-[family-name:var(--font-sans)] text-[12px] font-medium text-ink-3">
                  Directed Care
                </span>
              )}
              {facility.state_code === "AZ" && azMcProgram(facility).confirmed && (
                <span className="fp-tag rounded-full border border-teal/35 bg-teal-soft px-3 py-[5px] font-[family-name:var(--font-sans)] text-[12px] font-semibold text-teal-deep">
                  Memory care program confirmed
                </span>
              )}
              {caAlwListed(facility.state_code, facility.ca_alw_listed_as_of) && (
                <a
                  href={CA_ALW_SOURCE_URL}
                  target="_blank"
                  rel="noopener noreferrer"
                  title={caAlwBadgeTitle(facility.ca_alw_listed_as_of)}
                  className="fp-tag rounded-full border border-teal/35 bg-teal-soft px-3 py-[5px] font-[family-name:var(--font-sans)] text-[12px] font-semibold text-teal-deep transition-colors hover:border-teal"
                >
                  {CA_ALW_BADGE_LABEL}
                  <span className="sr-only"> ({caAlwBadgeTitle(facility.ca_alw_listed_as_of)})</span>
                </a>
              )}
              {isMc && facility.state_code !== "CO" && facility.state_code !== "AZ" && facility.state_code !== "WA" && facility.state_code !== "UT" && profile.memoryCareBasis.kind === "memory-care" && (
                <span className="fp-tag rounded-full bg-clearing-chip px-3 py-[5px] font-[family-name:var(--font-sans)] text-[12px] font-semibold text-teal">
                  Dementia-trained staff
                </span>
              )}
              {(() => {
                const status = formatLicenseStatus(facility.license_status);
                if (!status) return null;
                const tone =
                  status.tone === "danger"
                    ? "border-rust/40 bg-rust/10 text-rust"
                    : status.tone === "warn"
                      ? "border-amber-300 bg-amber-50 text-amber-800"
                      : "border-paper-rule bg-paper-2 text-ink-3";
                return (
                  <span
                    className={`fp-tag rounded-full border px-3 py-[5px] font-[family-name:var(--font-sans)] text-[12px] font-semibold ${tone}`}
                  >
                    {status.label}
                  </span>
                );
              })()}
              {/* Phone — visible on mobile only; desktop shows in address line below */}
              {phone && (
                <a
                  href={`tel:${phone.tel}`}
                  className="fp-tag rounded-full border border-clearing-rule-2 bg-clearing-card px-3 py-[5px] font-[family-name:var(--font-sans)] text-[12px] font-medium text-ink-3 transition-colors hover:text-ink md:hidden"
                >
                  {phone.display}
                </a>
              )}
            </div>

            {facility.license_status?.trim().toUpperCase() === "CLOSED" ? (
              <ClosedSuccessorLink successor={profile.addressSuccessor} />
            ) : null}

            {addr.line && (
              <div className="mt-4 flex flex-wrap items-baseline gap-x-4 gap-y-1 font-[family-name:var(--font-display)] text-[18px] italic leading-snug text-ink-2 sm:text-[20px]">
                <span>{addr.line}</span>
                {addr.neighborhood && (
                  <span className="font-[family-name:var(--font-sans)] text-[13px] not-italic tracking-[0.02em] text-ink-3">
                    {addr.neighborhood}
                  </span>
                )}
                {phone && (
                  <a
                    href={`tel:${phone.tel}`}
                    className="hidden font-[family-name:var(--font-sans)] text-[13px] not-italic tracking-[0.02em] text-ink-3 transition-colors hover:text-ink md:inline"
                  >
                    {phone.display}
                  </a>
                )}
                {website && (
                  <a
                    href={websiteHref(website)}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="font-[family-name:var(--font-sans)] text-[13px] not-italic tracking-[0.02em] text-teal underline decoration-teal/30 underline-offset-4 transition-colors hover:decoration-teal"
                  >
                    Website
                  </a>
                )}
                {facility.license_number && (() => {
                  const verifyUrl = regulatorLicensePageFor(
                    facility.state_code,
                    facility.license_number,
                  );
                  const verifyLabel = regulatorLicensePageLabel(facility.state_code);
                  return (
                    <>
                      {verifyUrl ? (
                        <a
                          href={verifyUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          title={verifyLabel}
                          className="font-[family-name:var(--font-sans)] text-[12px] font-medium not-italic tracking-[0.02em] text-teal underline decoration-teal/30 underline-offset-4 transition-colors hover:decoration-teal"
                        >
                          LIC# {facility.license_number} ↗
                        </a>
                      ) : (
                        <span className="font-[family-name:var(--font-sans)] text-[12px] font-medium not-italic tracking-[0.02em] text-teal">
                          LIC# {facility.license_number}
                        </span>
                      )}
                      {facility.state_code === "WA" ? (
                        <WaPreviousLicenseLink
                          slug={facility.slug}
                          licenseNumber={facility.license_number}
                          waFacilityType={facility.wa_facility_type}
                          className="font-[family-name:var(--font-sans)] text-[12px] font-medium not-italic tracking-[0.02em] text-teal underline decoration-teal/30 underline-offset-4 transition-colors hover:decoration-teal"
                        />
                      ) : null}
                    </>
                  );
                })()}
              </div>
            )}

            {/* Limited inspection history badge */}
            {profile.limitedHistory && !noInspectionData && (
              <div className="mt-3">
                <span className="inline-flex items-center gap-1 rounded-full border border-amber-300 bg-amber-50 px-2.5 py-1 font-[family-name:var(--font-sans)] text-[11px] font-medium uppercase tracking-[0.08em] text-amber-700">
                  Limited Inspection History · fewer than 4 records in 3 years
                </span>
              </div>
            )}

            {/* PDF-links-only badge — shown when no inspection narrative has been parsed */}
            {!profile.hasRealInspectionText && !noInspectionData && (
              <div className="mt-3">
                <span className="inline-flex items-center gap-1 rounded-full border border-amber-300 bg-amber-50 px-2.5 py-1 font-[family-name:var(--font-sans)] text-[11px] font-medium uppercase tracking-[0.08em] text-amber-700">
                  Inspection text not parsed · PDF links only
                </span>
              </div>
            )}

            {nursingHome || facility.state_code === "AZ" || !basisLineVisible(profile.memoryCareBasis) ? null : (
              <FacilityMemoryCareBasis basis={profile.memoryCareBasis} />
            )}

            {heroPeerPhrase ? (
              <div className="mt-4 flex items-center gap-4 border-t border-clearing-rule pt-4 md:hidden">
                <div>
                  <div className="mb-0.5 font-[family-name:var(--font-sans)] text-[11px] font-semibold uppercase tracking-[0.1em] text-ink-4">
                    Peer comparison
                  </div>
                  <div className="font-[family-name:var(--font-sans)] text-[15px] font-semibold leading-snug text-ink-2">
                    {heroPeerPhrase}
                  </div>
                  <a
                    href="#peer"
                    className="mt-1 block w-fit border-b border-teal/30 pb-px font-[family-name:var(--font-sans)] text-[12px] font-medium text-teal"
                  >
                    See full peer comparison
                  </a>
                </div>
              </div>
            ) : null}

            {/* Offer CTA — above the fold on all viewports */}
            <div className="mt-5">
              <FacilityRecordOfferButton inspectionRows={profile.totals.inspectionRows} />
              <FacilityShareButton facilityName={facility.name} />
            </div>
          </div>

          {/* Verdict card */}
          <VerdictCard profile={profile} />
        </div>
      </div>
    </section>
  );
}
