/**
 * Normalized facility profile loader.
 *
 * Single async function called by the facility page server component.
 * Returns a fully-resolved `FacilityProfile` so every section component
 * is a pure function of its props — no Supabase calls inside section components.
 *
 * Data sources wired here:
 *   • facilities table  (1 row)
 *   • inspections table (newest 25 on the profile; the full window on /inspections)
 *   • deficiencies table (rows for the visits that page renders, plus exact counts)
 *   • facility_snapshot() RPC (1 call — percentiles, sparkline, heatmap)
 *   • reviews table via loadPublishedReviews()
 *   • Per-state config via getStateProfileConfig()
 *   • SEO / JSON-LD builders
 */

import { notFound } from "next/navigation";
import { connection } from "next/server";
import { draftPreviewEnabled } from "@/lib/facility/draftPreview";
import {
  hasAnyInspection,
  inspectionCountFromQuery,
  inspectionListFromQuery,
} from "@/lib/facility/inspectionPresence";
import { loadDraftCohortCounts, type DraftCohortView } from "@/lib/facility/draftCohorts";
import { isNursingHome } from "@/lib/facility/productionAllowList";
import { cache } from "react";
import { clearDbCooldown, cooldownOpenNow, tripDbCooldown } from "@/lib/cache/failureCooldown";
import { fetchFacilitySnapshot } from "@/lib/facility/snapshotCache";
import { tryPublicSupabaseClient } from "@/lib/supabase/server";
import { loadFacilityCosts } from "@/lib/cost/loadFacilityCosts";
import type { CostRow } from "@/lib/cost/costBand";
import {
  loadPreviousLicensesAtAddress,
  type PreviousLicense,
} from "@/lib/facility/previousLicense";
import { regionFromSlug } from "@/lib/regions";
import {
  PROFILE_CITATION_WINDOW_YEARS,
  PROFILE_VISIBLE_VISITS,
  citationSummaryFromCounts,
  countsCoverProfileWindow,
  inspectionInProfileWindow,
  profileWindowStart,
} from "@/lib/facility/citationWindow";
import { hiddenVisitYearSpan } from "@/lib/facility/olderInspectionNote";
import {
  countableCitationOrFilterFor,
  isCountableCitationFor,
  isHiddenOrAttachedRow,
  isNeutralNoTextSummary,
  isOregon,
  OR_PEER_COMPARISON_HIDDEN,
  orHomeWithholdsCitationClaims,
} from "@/lib/facility/orHold";
import {
  ID_CHUNK,
  chunkIds,
  isUsableInspectionDate,
  latestInspectionDate,
  todayIsoDate,
} from "@/lib/data/inspectionDates";
import { hideOrPeerMetrics, snapshotForProfile } from "@/lib/facility/snapshotPublic";
import {
  assembleTitleCitations,
  titleCitationRowsFromLoaded,
  type TitleCitationInspection,
} from "@/lib/facility/titleCitations";
import { countyRegionContainingCitySlug } from "@/lib/regionsCountyLookup";
import { canonicalCitySlug, citySlugGroup } from "@/lib/redirects/saintCityAliases";
import { stateFromSlug } from "@/lib/states";
import { getStateProfileConfig, profileFacilityType } from "@/lib/states/profileConfig";
import { citationCarriesScaleValue, regulatorPublishesSeverityScale } from "@/lib/states/severityScale";
import { loadPublishedReviews } from "@/lib/reviews/loadPublishedReviews";
import { canonicalFor } from "@/lib/seo/canonical";
import type { ComplianceFlag } from "@/lib/facility/complianceFlag";
import { priorWaDshsFormsUrl } from "@/lib/facility/waPriorLicense";
import {
  loadAddressHistory,
  type AddressSuccessorLink,
  type PreviousFacilityAtAddress,
} from "@/lib/facility/addressSuccessor";
import { formatFacilityName } from "@/lib/facility/displayName";
import { facilityDisplayName } from "@/lib/facility/aliases";
import {
  buildBreadcrumbList,
  buildFacilityFaqPairs,
  buildFaqSchemaFromPairs,
  buildFacilityMedicalWebPage,
  buildLocalBusinessForFacility,
  buildReviewSchema,
  regulatorLicensePageFor,
} from "@/lib/seo/schema";
import { memoryCareBasis, dementiaAcceptanceTier, waCredentialFaqAnswer, waToldUsFaqAnswer } from "@/lib/facility/memoryCareBasis";
import type { MemoryCareBasis } from "@/lib/facility/memoryCareBasis";
import {
  inspectionDatePrecision,
  postedMonthToIsoDay,
  resolveProfileVisits,
} from "@/lib/facility/inspectionPrecision";
import { formatRecordDate, type DatePrecision } from "@/lib/format/formatRecordDate";
import { seriousFindingCounts } from "@/lib/facility/seriousFindings";
import { freshenTourQuestions } from "@/lib/facility/tourQuestions";
import { combinedVisitNote, summarizeVisitKinds, withArticle } from "@/lib/facility/visitLabel";
import { newestCitedDate, snapshotSeverityForCopyFromSnapshot } from "@/lib/facility/pageCopy";
import type {
  Facility,
  Deficiency,
  DataDepth,
  InspectionVisibilityTier,
  OrRegulatoryAction,
  OrViolation,
} from "@/lib/types";
import { finalizeJsonLd, type GateInspection } from "@/lib/quality/gate";
import type { StateProfileConfig, Rule } from "@/lib/states/profileConfig";
import type { Review } from "@/components/reviews/ReviewCard";
import type { Region } from "@/lib/regions";
import type { StateInfo } from "@/lib/states";

/** Free-tier display cap: show at most this many years of inspection history. */
export const INSPECTION_DISPLAY_YEARS = PROFILE_CITATION_WINDOW_YEARS;

// ─────────────────────────────────────────────────────────────────
// Raw DB row types (narrower than full Inspection / Deficiency)
// ─────────────────────────────────────────────────────────────────

export type InspectionRow = {
  id: string;
  inspection_date: string;
  inspection_type: string | null;
  is_complaint: boolean;
  complaint_id: string | null;
  total_deficiency_count: number | null;
  narrative_summary: string | null;
  source_url: string | null;
  source_event_id: string | null;
  /** Populated at ingest time: "CMS", "UT-CCL", "OR-DHS", "WA-DSHS", etc.
   *  Used to correctly label citations when a facility mixes CMS NF data with
   *  state ALF data (e.g. Utah). */
  source_agency: string | null;
  raw_data: {
    /** Which reader read the report. Pennsylvania only. */
    reader?: string;
    outcome?: string;
    /** Minnesota's complaint outcome, for example "SUBSTANTIATED". */
    status?: string | null;
    /** Colorado's complaint outcome, for example "Unsubstantiated". */
    complaint_findings?: string | null;
    /** Colorado's own opening sentence, for example "A relicensure survey with complaint #CO1 was completed". */
    inspection_comments?: string | null;
    inspector_name?: string;
    narrative?: string;
    duration_minutes?: number;
    areas_examined?: string;
    washington?: boolean;
    posted_month?: string;
    co_event_id?: string;
    /** Arizona ADHS official type, for example "Complaint;Compliance (Annual)". */
    inspection_type_raw?: string | null;
    /** Missouri DHSS survey category, which can name a complaint and a licensure survey. */
    survey_category?: string | null;
    /** Illinois FOIA subtype list. A semicolon separates kinds. */
    survey_subtype?: string | null;
    /** Texas HHSC visit history: "Renewal" or "Initial" on a full inspection, and "First" or "Follow-up". */
    full_book_type?: string | null;
    visit_sequence?: string | null;
  } | null;
  /** Day vs month-only. WA DSHS Forms pages often give a posted month. */
  datePrecision: DatePrecision;
};

// ─────────────────────────────────────────────────────────────────
// Narrative validity
// ─────────────────────────────────────────────────────────────────

const WA_PLACEHOLDER_RE = /^—:\s*WA DSHS report:/i;
const URL_RE = /^https?:\/\//i;

/**
 * True when a deficiency has real text in its description or inspector_narrative —
 * not a URL, not the WA placeholder label, and substantive length (≥ 50 chars).
 *
 * OR stores allegation text in deficiency rows (not in raw_data.narrative), so
 * this check is needed to correctly detect real data for OR, TX, and similar states.
 */
function deficiencyHasRealText(def: DeficiencyRow): boolean {
  const candidates = [def.description, def.inspector_narrative];
  for (const text of candidates) {
    if (!text || text.trim().length < 50) continue;
    if (URL_RE.test(text.trim())) continue;
    if (WA_PLACEHOLDER_RE.test(text.trim())) continue;
    if (text.trim().startsWith("WA DSHS report:")) continue;
    return true;
  }
  return false;
}

/**
 * Returns true when an inspection has real inspector prose — either in
 * raw_data.narrative (CA, MN, some WA) or in its associated deficiency rows.
 * Pass `state` so an Oregon null-code row and the neutral Oregon summary
 * line do not count as stored text. Callers that omit `state` keep the
 * previous behaviour.
 *
 * Criteria for narrative path (all must pass):
 *   1. narrative field exists and is non-empty
 *   2. length ≥ 100 chars
 *   3. does not start with the known WA bundle-builder placeholder pattern
 *   4. does not consist entirely of WA placeholder lines (multi-PDF concatenation)
 */
export function inspectionHasRealNarrative(
  insp: InspectionRow,
  defs?: DeficiencyRow[],
  state?: string | null,
): boolean {
  // Path 1: real text in raw_data.narrative (CA, MN, TX-native)
  const narrative = insp.raw_data?.narrative?.trim();
  if (narrative && narrative.length >= 100 && !WA_PLACEHOLDER_RE.test(narrative)) {
    // Guard against multi-PDF placeholder concatenation: every non-empty line
    // starts with "—: WA DSHS report:" — still fake even if total length > 100.
    const lines = narrative.split(/\n+/).map((l) => l.trim()).filter(Boolean);
    const allPlaceholder = lines.every(
      (l) => WA_PLACEHOLDER_RE.test(l) || l.startsWith("—:"),
    );
    if (!allPlaceholder) return true;
  }

  // Path 2: real text in deficiency rows. An Oregon null-code row is the old
  // attached allegation and does not count, even if its text is long.
  if (
    defs &&
    defs.some((row) => !isHiddenOrAttachedRow(state, row.code) && deficiencyHasRealText(row))
  ) {
    return true;
  }

  // Path 3: narrative_summary column (AZ Care Check REST API — stores prose there
  // instead of raw_data.narrative; also future states that follow the same pattern).
  // The two Oregon template lines are not inspector prose.
  const narrativeSummary = insp.narrative_summary?.trim();
  if (
    narrativeSummary &&
    narrativeSummary.length >= 100 &&
    !isNeutralNoTextSummary(narrativeSummary)
  ) {
    return true;
  }

  return false;
}

export type DeficiencyRow = {
  id: string;
  inspection_id: string;
  class: string | null;
  code: string | null;
  severity: number | null;
  scope: string | null;
  scope_severity_code: string | null;
  immediate_jeopardy: boolean;
  description: string | null;
  inspector_narrative: string | null;
  state_severity_raw: string | null;
  is_repeat: boolean;
  /** The home's plan, or the state's follow-up, when that state publishes one. */
  plan_of_correction: string | null;
  /** Dollars, when the state assessed a fine on this finding. Numeric columns arrive as strings. */
  civil_money_penalty: string | number | null;
  /** Pennsylvania uses this as the DHS corrected flag. Other states may store a default. */
  status: string | null;
};

// ─────────────────────────────────────────────────────────────────
// facility_snapshot RPC return shape
// ─────────────────────────────────────────────────────────────────

export type SnapshotMetric = {
  value: number;
  peer_median: number;
  /**
   * On the raw RPC row only. snapshotForProfile removes it before the
   * profile is stored.
   */
  percentile?: number | null;
  /** True when this figure has no comparison. Set as the percentile is removed. */
  figureMissing?: boolean;
};

export type SnapshotPayload = {
  facility: {
    id: string;
    name: string;
    beds: number | null;
    state_code: string;
    license_type: string | null;
  };
  peer_set: {
    definition: string;
    n: number;
    fallback_level: number;
    /** Present after migration 0089. Absent on the live snapshot. */
    layer?: "overall" | "memory-care" | string;
  };
  /** Memory-care layer. Absent until 0089, and absent for a non-memory-care home. */
  memory_care_peer_set?: {
    definition: string;
    n: number;
    fallback_level: number;
    layer?: string;
  } | null;
  memory_care_metrics?: {
    severity: SnapshotMetric;
    repeats: SnapshotMetric;
    frequency: SnapshotMetric;
    trajectory: SnapshotMetric;
  } | null;
  memory_care_severity_measured?: boolean | null;
  metrics: {
    severity: SnapshotMetric;
    repeats: SnapshotMetric;
    frequency: SnapshotMetric;
    trajectory: SnapshotMetric;
  };
  grade: { letter: string; composite_percentile: number } | null;
  has_inspections: boolean;
  /**
   * False when half or more of the peer group's findings have no severity
   * and no class. Missing means an older snapshot, which is treated as measured.
   */
  severity_measured?: boolean;
  trajectory_series: Array<{
    month: string;
    facility_score: number;
    peer_median_score: number;
  }>;
  heatmap: Array<{
    severity: number;
    scope: string;
    count: number;
    tags: string[] | null;
  }>;
  pull_quote: { date: string; tag: string | null; text: string } | null;
};

// ─────────────────────────────────────────────────────────────────
// Normalized output types
// ─────────────────────────────────────────────────────────────────

export type TimelinePoint = {
  month: string;
  facilityScore: number;
  peerMedianScore: number;
  cited: boolean;
  /** True when this point is the current calendar month (data still accumulating). */
  isCurrent?: boolean;
};

export type ScopeSeverityCell = {
  sev: 1 | 2 | 3 | 4;
  scope: "isolated" | "pattern" | "widespread";
  count: number;
  tags: string[];
};

export type RuleCard = Rule & { citedDate: string | null };

export type MapState = {
  lat: number;
  lon: number;
  mapboxToken: string | null;
};

export interface FacilityProfile {
  facility: Facility;
  /**
   * An inspection or citation read failed, timed out, or was skipped.
   * The counts below are not a real zero in that case.
   */
  degraded: boolean;
  degradedReasons: string[];
  state: StateInfo;
  region: Region | null;
  county: { name: string; slug: string } | null;
  cfg: StateProfileConfig;

  /** Inspection rows this page renders, most-recent-first, inside the 3-year window. */
  inspections: InspectionRow[];
  /**
   * Newest-first visits for the 90-day severe line. The profile renders
   * `inspections` only. This list adds the next page when those 25 rows
   * have no deficiency but the window count is greater than zero.
   */
  recordInspections: InspectionRow[];
  /**
   * Every stored inspection date and source URL, including rows outside the
   * display window. The quality gate reads this. It is not rendered.
   */
  gateInspections: GateInspection[];
  /** Deficiency rows keyed by inspection_id (only for visible inspections). */
  deficienciesByInspection: Map<string, DeficiencyRow[]>;
  totals: {
    inspections: number;
    deficiencies: number;
    /** Deficiencies on record, including those older than the display window. */
    allTimeDeficiencies: number;
    typeA: number;
    typeB: number;
    /** Rows in the window whose class is neither Type A nor Type B. */
    other: number;
    /** Substantiated complaints with no deficiency rows. Not added to the CA headline. */
    substantiatedWithoutRows: number;
    /** Newest deficiency row inside the rendered window. */
    lastCitation: string | null;
    /** Newest deficiency row in the bounded inspection list, any year. */
    lastCitationAllTime: string | null;
    /** A deficiency row exists on a visit older than the 3-year window. */
    olderCitation: boolean;
    /** Oldest inspection we hold. Set when that list has no deficiency row. */
    earliestInspectionDate: string | null;
    /**
     * Inspection rows with a date. Zero means the file is empty.
     * When `degraded` is true, zero means the read failed.
     */
    inspectionRows: number;
    /**
     * Citations per inspection in the same window as `deficiencies`.
     * Null when the row read failed.
     */
    citationsByInspection: TitleCitationInspection[] | null;
    /** Same citations, summed by calendar year. */
    citationsByYear: Record<number, number> | null;
  };
  /** Released state enforcement flag. Pending Tier 1 is not public. */
  complianceFlag: ComplianceFlag | null;
  /** Count of inspections older than INSPECTION_DISPLAY_YEARS that are hidden in free tier. */
  hiddenOlderCount: number;
  /** Window visits not included in `inspections`. The profile links them to /inspections. */
  olderWindowVisits: number;
  /** Complaint investigations inside the profile window. Exact, not the length of the rendered list. */
  windowComplaints: number;
  /**
   * Visits in the window whose official type names a complaint and another kind.
   * Null when the light list does not cover the window, and on Washington pages,
   * where a complaint stays a complaint investigation in the headline.
   */
  combinedVisitNote: string | null;
  /** Year of the oldest inspection on record (used for footer copy). Null when no inspections exist. */
  oldestHiddenYear: number | null;
  /** Oldest calendar year among visits dated before the 3-year window. */
  hiddenOldestYear: number | null;
  /** Newest calendar year among those same hidden visits. Equal to the oldest when they share a year. */
  hiddenNewestYear: number | null;
  /** Depth of historical coverage based on full ingested history span. */
  dataDepth: DataDepth;
  /** True when fewer than 4 inspections exist within the INSPECTION_DISPLAY_YEARS window. */
  limitedHistory: boolean;
  /** Which display tier is currently active. Always "free" until premium is built. */
  visibilityTier: InspectionVisibilityTier;

  /**
   * True when at least one inspection in the display window has real narrative text
   * (not a URL placeholder). False for WA facilities where PDFs have not been parsed.
   * When false the page degrades: AI summaries are hidden and a banner
   * explaining the gap is shown. Rank fields are omitted from the snapshot either way.
   */
  hasRealInspectionText: boolean;

  /**
   * Oregon portal reports. Absent on a partial profile built by a test.
   * A failed read sets orReportsUnavailable and leaves the lists empty.
   */
  orViolations?: OrViolation[];
  orRegulatoryActions?: OrRegulatoryAction[];
  orReportsUnavailable?: boolean;
  /** True on a real Oregon profile while citation claims are withheld. */
  orCitationClaimsWithheld?: boolean;

  /** Raw output from facility_snapshot() RPC. null when unavailable. */
  snapshot: SnapshotPayload | null;
  /**
   * Draft-preview counts when the snapshot has no layer field.
   * Null on production pages.
   */
  draftCohorts: DraftCohortView | null;
  /** 24-month trajectory derived from snapshot.trajectory_series. */
  timeline: TimelinePoint[];
  /** 4×3 scope×severity grid derived from snapshot.heatmap. */
  scopeSeverityGrid: ScopeSeverityCell[];

  /** Rules with "Cited <date>" pill computed from citation history. */
  rulesCards: RuleCard[];
  /** Tour questions from facility.content.tour_questions. */
  tourQuestions: string[];
  /** State-file basis for listing this home as memory care. */
  memoryCareBasis: MemoryCareBasis;
  /** FAQ pairs. The visible section and the FAQ JSON-LD use this same list. */
  faqPairs: Array<{ q: string; a: string }>;
  /** Newest inspection we fetched, including those outside the three-year window. */
  latestVisit: {
    date: string;
    type: string | null;
    isComplaint: boolean;
    precision: DatePrecision;
    kindLabel: string;
  } | null;
  /**
   * Newest visit that is an inspection. Non-WA states copy latestVisit.
   * Washington does not treat a complaint investigation as an inspection.
   */
  latestInspection: {
    date: string;
    type: string | null;
    isComplaint: boolean;
    precision: DatePrecision;
    kindLabel: string;
  } | null;
  /** Washington only. Newest complaint investigation. Null for every other state. */
  latestComplaint: {
    date: string;
    precision: DatePrecision;
  } | null;

  reviews: Review[];
  /** Photo URLs — up to 5 for the gallery; sourced from photo_urls[] with photo_url fallback. */
  photoUrls: string[];
  /** Per-photo source metadata for attribution display (Google Places API TOS requirement). */
  photoSources: Array<{ url: string; source: string; attribution: string }>;
  mapState: MapState | null;

  canonicalUrl: string;
  backHref: string;
  backLabel: string;
  breadcrumbTrail: { name: string; url: string }[];
  jsonLd: object[];

  /**
   * WA memory-care signal badges.
   * Non-null only for WA facilities; null for all other states.
   * Memory Care Certified, a Specialized Dementia Care contract, or the
   * confirmed-accepts badge, or the dementia-credential badge.
   */
  waMcSignals: {
    memoryCare: boolean;
    sdcp: boolean;
    acceptsDementia: boolean;
    dementiaCredential: boolean;
    cmsOverallRating: number | null;
  } | null;

  /**
   * OR memory-care signal badges.
   * Non-null only for OR facilities; null for all other states.
   */
  orMcSignals: {
    mceEndorsed: boolean;
    mceEvidence: string | null;
    afhClass: number | null;
    enhancedOversight: boolean;
    unendorsedMcViolation: boolean;
  } | null;

  /**
   * True for WA Adult Family Homes (2–6 bed residential houses).
   * When true: no default street view, no exterior photos, smaller card treatment.
   * Privacy flag per wa_afh_residential_flag column.
   */
  isAfhResidential: boolean;

  /**
   * Closed homes that named this row as the new license at the same address.
   * Their inspections are not part of `inspections`, `totals`, or JSON-LD.
   */
  previousFacilitiesAtAddress: PreviousFacilityAtAddress[];
  /** Set on a closed row when the new home at this address is publishable. */
  addressSuccessor: AddressSuccessorLink | null;
  /** Other licenses at this street. Empty when the read failed; see degradedReasons. */
  previousLicenses: PreviousLicense[];
  /** Listed prices. Empty when the read failed; see degradedReasons. */
  costRows: CostRow[];
}

// ─────────────────────────────────────────────────────────────────
// Internal loaders
// ─────────────────────────────────────────────────────────────────

/**
 * Columns the profile, its JSON-LD, and the publish gate read off this row.
 * `ca_memory_care_designation_basis` is on the type and in migration 0013,
 * and it is not a column on the live database, so it stays off this list.
 * `photo_urls` and `photo_sources` are not on the Facility type; the gallery
 * reads them from the same row.
 */
const PROFILE_FACILITY_SELECT =
  "id, state_code, name, slug, city, city_slug, street, zip, beds, license_number, license_type, license_status, license_status_detail, license_expiration, facility_type, or_facility_type, care_category, capacity_tier, operator_name, management_company, ownership_type, certification_type, cms_id, cms_star_rating, phone, phone_override, website, marketing_name, name_aliases, latitude, longitude, source_url, photo_url, photo_attribution, photo_urls, photo_sources, content, publishable, created_at, updated_at, last_inspection_date, state_records_checked_at, historical_city_slugs, serves_memory_care, memory_care_designation, memory_care_disclosure_filed, memory_care_disclosure_source, ca_cdss_client_served, ca_cdss_client_served_checked_at, tx_alzheimer_certified, tx_alzheimer_cert_no, mc_designation_type, mc_program_confirmed, mc_program_source_url, mc_program_quote, mc_review_notes, mc_program_checked_at, mc_signal_apfm_listed, mc_signal_caring_listed, mc_signal_explicit_name, il_dementia_program_flag, il_license_subtype, mn_dementia_care_licensed, mn_lic_type, mo_alzheimer_scu, mo_level_of_care, az_memory_care_endorsed, az_license_level, wa_facility_type, wa_dementia_care_contract, wa_memory_care_certified, wa_earc_sdc_contracted, wa_dementia_specialty, wa_contract_types, wa_afh_residential_flag, wa_county, co_care_setting, afh_class, mce_endorsed, mce_evidence, enhanced_oversight, or_accepts_medicaid, ca_alw_listed_as_of, secure_beds, unendorsed_mc_violation, cms_overall_rating";

async function fetchFacility(
  stateCode: string,
  citySlug: string,
  facilitySlug: string,
  includeUnpublished = false,
): Promise<{ facility: Facility | null; error: string | null; configured: boolean }> {
  const supabase = tryPublicSupabaseClient();
  if (!supabase) return { facility: null, error: null, configured: false };

  let query = supabase
    .from("facilities")
    .select(PROFILE_FACILITY_SELECT)
    .eq("state_code", stateCode)
    .in("city_slug", citySlugGroup(stateCode, citySlug))
    .eq("slug", facilitySlug);
  if (!includeUnpublished) query = query.eq("publishable", true);
  const { data, error } = await query.limit(1);

  if (error) return { facility: null, error: error.message, configured: true };
  const row = (data ?? [])[0] as Omit<Facility, "ca_memory_care_designation_basis"> | undefined;
  // State refreshes rewrite `phone`; a number the home gave us is kept apart.
  // The designation-basis column is not on the live database, so the profile
  // carries null the same way a row without that column did.
  const facility = row
    ? {
        ...row,
        ca_memory_care_designation_basis: null,
        phone: row.phone_override ?? row.phone,
      }
    : null;
  return { facility, error: null, configured: true };
}

async function fetchComplianceFlag(
  facilityId: string,
): Promise<{ flag: ComplianceFlag | null; reason: string | null }> {
  const supabase = tryPublicSupabaseClient();
  if (!supabase) return { flag: null, reason: null };
  if (cooldownOpenNow("profile")) {
    return { flag: null, reason: "compliance-flag: database cooldown" };
  }
  const { data, error } = await supabase
    .from("facility_compliance_flags")
    .select("tier, banner_text, docs, checked_at")
    .eq("facility_id", facilityId)
    .maybeSingle();
  if (error) {
    console.error(`[loadFacilityProfile] compliance-flag: ${error.message}`);
    tripDbCooldown(Date.now(), "profile");
    return { flag: null, reason: `compliance-flag: ${error.message}` };
  }
  if (!data?.banner_text) return { flag: null, reason: null };
  if (data.tier !== 1 && data.tier !== 2 && data.tier !== 3) return { flag: null, reason: null };
  return {
    flag: {
      tier: data.tier,
      banner_text: data.banner_text,
      docs: Array.isArray(data.docs) ? data.docs : [],
      checked_at: data.checked_at,
    },
    reason: null,
  };
}

const INSPECTION_PAGE = 1000;
const FULL_RECORD_PAGE = 100;
export const LIGHT_LIST_CAP = 500;
const INSPECTION_SELECT =
  "id, inspection_date, inspection_type, is_complaint, complaint_id, total_deficiency_count, narrative_summary, source_url, source_event_id, source_agency, raw_data";
const DEFICIENCY_SELECT =
  "id, inspection_id, class, code, severity, scope, scope_severity_code, immediate_jeopardy, description, inspector_narrative, state_severity_raw, is_repeat, plan_of_correction, civil_money_penalty, status";

type LightInspection = {
  id: string;
  inspection_date: string;
  inspection_type: string | null;
  is_complaint: boolean | null;
  source_url: string | null;
  source_event_id: string | null;
  source_agency: string | null;
  total_deficiency_count: number | null;
  outcome: string | null;
  co_event_id: string | null;
  inspection_type_raw: string | null;
  survey_category: string | null;
  survey_subtype: string | null;
  full_book_type: string | null;
  visit_sequence: string | null;
};

type ProfileInspectionBundle = {
  /** Visits this page renders, newest first, inside the three-year window. */
  displayInspections: InspectionRow[];
  /** Display visits plus any later page fetched so a citation outside the first 25 can still be named. */
  walkInspections: InspectionRow[];
  deficiencies: DeficiencyRow[];
  light: LightInspection[];
  allTimeInspections: number;
  windowInspections: number;
  windowComplaints: number;
  windowDeficiencies: number;
  windowTypeA: number;
  windowTypeB: number;
  allTimeDeficiencies: number;
  substantiatedWithoutRows: number;
  /** Deficiency rows on visits older than the window. A head count, not a row fetch. */
  olderCitationCount: number;
  /** Newest older visit that has a deficiency row. Null when the window already has one. */
  olderCitationDate: string | null;
  earliestInspectionDate: string | null;
  /** Oldest and newest years of visits dated before the profile window. */
  hiddenOldestYear: number | null;
  hiddenNewestYear: number | null;
  /** Empty when every inspection and citation read succeeded. */
  degradedReasons: string[];
  /**
   * Countable deficiency rows per window inspection. Null when that read
   * failed. Empty when the window has no countable deficiency row.
   */
  windowCitationRows: TitleCitationInspection[] | null;
  /**
   * Window complaint visits marked Substantiated that have no deficiency row.
   * Null when that read failed.
   */
  substantiatedWithoutRowDates: string[] | null;
};

function withPrecision(row: Omit<InspectionRow, "datePrecision">): InspectionRow {
  return { ...row, datePrecision: inspectionDatePrecision(row) };
}

function sortNewest(rows: InspectionRow[]): InspectionRow[] {
  return [...rows].sort((a, b) => {
    const byDate = b.inspection_date.localeCompare(a.inspection_date);
    return byDate === 0 ? b.id.localeCompare(a.id) : byDate;
  });
}

/** The subset of the Supabase client these reads use. Tests pass a fake. */
export interface InspectionReadClient {
  from(table: string): InspectionFilterBuilder;
}

export interface InspectionFilterBuilder extends PromiseLike<InspectionQueryResult> {
  select(columns: string, options?: { count?: "exact"; head?: boolean }): InspectionFilterBuilder;
  eq(column: string, value: unknown): InspectionFilterBuilder;
  lte(column: string, value: unknown): InspectionFilterBuilder;
  gte(column: string, value: unknown): InspectionFilterBuilder;
  lt(column: string, value: unknown): InspectionFilterBuilder;
  not(column: string, operator: string, value: unknown): InspectionFilterBuilder;
  in(column: string, values: readonly unknown[]): InspectionFilterBuilder;
  or(filters: string): InspectionFilterBuilder;
  order(column: string, options: { ascending: boolean }): InspectionFilterBuilder;
  limit(count: number): InspectionFilterBuilder;
  range(from: number, to: number): InspectionFilterBuilder;
}

type InspectionQueryResult = {
  data: unknown;
  error: { message: string } | null;
  count?: number | null;
};

class ReadFailed extends Error {
  constructor(
    readonly read: string,
    message: string,
  ) {
    super(message);
  }
}

function emptyInspectionBundle(degradedReasons: string[] = []): ProfileInspectionBundle {
  return {
    displayInspections: [],
    walkInspections: [],
    deficiencies: [],
    light: [],
    allTimeInspections: 0,
    windowInspections: 0,
    windowComplaints: 0,
    windowDeficiencies: 0,
    windowTypeA: 0,
    windowTypeB: 0,
    allTimeDeficiencies: 0,
    substantiatedWithoutRows: 0,
    olderCitationCount: 0,
    olderCitationDate: null,
    earliestInspectionDate: null,
    hiddenOldestYear: null,
    hiddenNewestYear: null,
    degradedReasons,
    windowCitationRows: null,
    substantiatedWithoutRowDates: null,
  };
}

async function readQuery(
  read: string,
  request: PromiseLike<InspectionQueryResult>,
): Promise<{ data: unknown; count: number | null }> {
  let result: InspectionQueryResult;
  try {
    result = await request;
  } catch (err) {
    throw new ReadFailed(read, err instanceof Error ? err.message : "failed");
  }
  if (result.error) throw new ReadFailed(read, result.error.message || "failed");
  return { data: result.data, count: result.count ?? null };
}

/**
 * Inspection and citation reads for one facility. A timeout, a PostgREST
 * error, or the database cooldown returns empty arrays with a reason.
 * Those arrays are not an empty file.
 */
export async function readInspectionBundle(
  db: InspectionReadClient,
  facilityId: string,
  detail: "summary" | "full",
  stateCode?: string | null,
): Promise<ProfileInspectionBundle> {
  if (cooldownOpenNow("profile")) {
    return emptyInspectionBundle(["database cooldown"]);
  }

  try {
    const today = todayIsoDate();
    const windowStart = profileWindowStart(today);

    const lightResult = await readQuery(
      "light-list",
      db
        .from("inspections")
        .select(
          "id, inspection_date, inspection_type, is_complaint, source_url, source_event_id, source_agency, total_deficiency_count, outcome:raw_data->>outcome, co_event_id:raw_data->>co_event_id, inspection_type_raw:raw_data->>inspection_type_raw, survey_category:raw_data->>survey_category, survey_subtype:raw_data->>survey_subtype, full_book_type:raw_data->>full_book_type, visit_sequence:raw_data->>visit_sequence",
        )
        .eq("facility_id", facilityId)
        .lte("inspection_date", today)
        .order("inspection_date", { ascending: false })
        .order("id", { ascending: false })
        .limit(LIGHT_LIST_CAP),
    );
    const lightRows = inspectionListFromQuery({
      data: (lightResult.data ?? null) as LightInspection[] | null,
      error: null,
    });
    const light = lightRows.filter((row) => isUsableInspectionDate(row.inspection_date, today));
    if (lightRows.length >= LIGHT_LIST_CAP) {
      console.error("[loadFacilityProfile] light inspection list hit 500", facilityId);
    }

    async function inspectionHead(windowed: boolean, complaintsOnly: boolean): Promise<number> {
      let query = db
        .from("inspections")
        .select("id", { count: "exact", head: true })
        .eq("facility_id", facilityId);
      if (windowed || complaintsOnly) {
        query = query.lte("inspection_date", today).not("inspection_date", "is", null);
      }
      if (windowed) query = query.gte("inspection_date", windowStart);
      if (complaintsOnly) query = query.eq("is_complaint", true);
      const result = await readQuery("inspection-count", query);
      try {
        return inspectionCountFromQuery({ count: result.count, error: null });
      } catch (err) {
        throw new ReadFailed("inspection-count", err instanceof Error ? err.message : "failed");
      }
    }

    const [allTimeInspections, windowInspections, windowComplaints] = await Promise.all([
      inspectionHead(false, false),
      inspectionHead(true, false),
      inspectionHead(true, true),
    ]);

    const windowIds = light
      .filter((row) => inspectionInProfileWindow(row.inspection_date, today))
      .map((row) => row.id);
    const allIds = light.map((row) => row.id);

    async function deficiencyHead(ids: string[], klass: "Type A" | "Type B" | null): Promise<number> {
      let total = 0;
      for (const chunk of chunkIds(ids, ID_CHUNK)) {
        let query = db
          .from("deficiencies")
          .select("id", { count: "exact", head: true })
          .in("inspection_id", chunk)
          .or(countableCitationOrFilterFor(stateCode));
        if (klass) query = query.eq("class", klass);
        const result = await readQuery("deficiency-count", query);
        if (result.count == null) throw new ReadFailed("deficiency-count", "Deficiency count failed");
        total += result.count;
      }
      return total;
    }

    const [windowDeficiencies, windowTypeA, windowTypeB, allTimeDeficiencies] = await Promise.all([
      deficiencyHead(windowIds, null),
      deficiencyHead(windowIds, "Type A"),
      deficiencyHead(windowIds, "Type B"),
      deficiencyHead(allIds, null),
    ]);

    const olderCitationCount = Math.max(0, allTimeDeficiencies - windowDeficiencies);
    let olderCitationDate: string | null = null;
    if (windowDeficiencies === 0 && olderCitationCount > 0) {
      const olderRows = light.filter((row) => !inspectionInProfileWindow(row.inspection_date, today));
      for (const chunk of chunkIds(olderRows, ID_CHUNK)) {
        const cited = new Set<string>();
        for (let from = 0; ; from += INSPECTION_PAGE) {
          const pageResult = await readQuery(
            "older-citation-date",
            db
              .from("deficiencies")
              .select("inspection_id, code")
              .in(
                "inspection_id",
                chunk.map((row) => row.id),
              )
              .order("id", { ascending: true })
              .range(from, from + INSPECTION_PAGE - 1),
          );
          const page = (pageResult.data ?? []) as Array<{ inspection_id: string; code: string | null }>;
          for (const row of page) {
            if (isCountableCitationFor(stateCode, row.code)) cited.add(row.inspection_id);
          }
          if (page.length < INSPECTION_PAGE) break;
        }
        const hit = newestCitedDate(chunk, cited);
        if (hit) {
          olderCitationDate = hit.inspection_date;
          break;
        }
      }
    }

    let earliestInspectionDate: string | null = null;
    if (allTimeDeficiencies === 0 && light.length > 0) {
      if (((lightResult.data as unknown[] | null)?.length ?? 0) >= LIGHT_LIST_CAP) {
        const earliest = await readQuery(
          "earliest-inspection",
          db
            .from("inspections")
            .select("inspection_date")
            .eq("facility_id", facilityId)
            .lte("inspection_date", today)
            .order("inspection_date", { ascending: true })
            .order("id", { ascending: true })
            .limit(1),
        );
        const row = ((earliest.data ?? []) as Array<{ inspection_date?: string }>)[0];
        earliestInspectionDate = row?.inspection_date ?? null;
        if (!earliestInspectionDate) {
          throw new ReadFailed("earliest-inspection", "Earliest inspection date missing");
        }
      } else {
        earliestInspectionDate = light[light.length - 1]?.inspection_date ?? null;
      }
    }

    const substantiatedIds = light
      .filter(
        (row) =>
          inspectionInProfileWindow(row.inspection_date, today) &&
          row.is_complaint === true &&
          row.outcome === "Substantiated",
      )
      .map((row) => row.id);
    const withDeficiency = new Set<string>();
    for (const chunk of chunkIds(substantiatedIds, ID_CHUNK)) {
      for (let from = 0; ; from += INSPECTION_PAGE) {
        const pageResult = await readQuery(
          "substantiated-rows",
          db
            .from("deficiencies")
            .select("inspection_id, code")
            .in("inspection_id", chunk)
            .order("id", { ascending: true })
            .range(from, from + INSPECTION_PAGE - 1),
        );
        const page = (pageResult.data ?? []) as Array<{ inspection_id: string; code: string | null }>;
        for (const row of page) {
          if (isCountableCitationFor(stateCode, row.code)) withDeficiency.add(row.inspection_id);
        }
        if (page.length < INSPECTION_PAGE) break;
      }
    }
    const substantiatedWithoutRows = substantiatedIds.filter((id) => !withDeficiency.has(id)).length;
    const substantiatedWithoutRowDates = light
      .filter((row) => substantiatedIds.includes(row.id) && !withDeficiency.has(row.id))
      .map((row) => row.inspection_date.slice(0, 10));

    async function fetchDeficiencyRows(ids: string[]): Promise<DeficiencyRow[]> {
      const deficiencies: DeficiencyRow[] = [];
      for (const chunk of chunkIds(ids, ID_CHUNK)) {
        for (let from = 0; ; from += INSPECTION_PAGE) {
          const pageResult = await readQuery(
            "deficiency-rows",
            db
              .from("deficiencies")
              .select(DEFICIENCY_SELECT)
              .in("inspection_id", chunk)
              .order("id", { ascending: true })
              .range(from, from + INSPECTION_PAGE - 1),
          );
          const raw = (pageResult.data ?? []) as DeficiencyRow[];
          deficiencies.push(...raw.filter((row) => isCountableCitationFor(stateCode, row.code)));
          if (raw.length < INSPECTION_PAGE) break;
        }
      }
      return deficiencies;
    }

    async function fetchWindowPage(
      from: number,
      size: number,
    ): Promise<{ rows: InspectionRow[]; rawCount: number }> {
      const pageResult = await readQuery(
        "inspection-page",
        db
          .from("inspections")
          .select(INSPECTION_SELECT)
          .eq("facility_id", facilityId)
          .gte("inspection_date", windowStart)
          .lte("inspection_date", today)
          .order("inspection_date", { ascending: false })
          .order("id", { ascending: false })
          .range(from, from + size - 1),
      );
      const raw = (pageResult.data ?? []) as Omit<InspectionRow, "datePrecision">[];
      return {
        rawCount: raw.length,
        rows: raw.filter((row) => isUsableInspectionDate(row.inspection_date, today)).map(withPrecision),
      };
    }

    let displayInspections: InspectionRow[] = [];
    let walkInspections: InspectionRow[] = [];
    let deficiencies: DeficiencyRow[] = [];

    if (detail === "full") {
      for (let from = 0; ; from += FULL_RECORD_PAGE) {
        const page = await fetchWindowPage(from, FULL_RECORD_PAGE);
        displayInspections.push(...page.rows);
        if (page.rawCount < FULL_RECORD_PAGE) break;
      }
      walkInspections = displayInspections;
      deficiencies = await fetchDeficiencyRows(displayInspections.map((row) => row.id));
    } else {
      displayInspections = (await fetchWindowPage(0, PROFILE_VISIBLE_VISITS)).rows;
      walkInspections = displayInspections;
      deficiencies = await fetchDeficiencyRows(displayInspections.map((row) => row.id));
      if (deficiencies.length === 0 && windowDeficiencies > 0) {
        const windowLight = light.filter((row) => inspectionInProfileWindow(row.inspection_date, today));
        for (let index = PROFILE_VISIBLE_VISITS; index < windowLight.length; index += PROFILE_VISIBLE_VISITS) {
          const ids = windowLight.slice(index, index + PROFILE_VISIBLE_VISITS).map((row) => row.id);
          if (ids.length === 0) break;
          const pageResult = await readQuery(
            "later-inspection-page",
            db.from("inspections").select(INSPECTION_SELECT).in("id", ids),
          );
          const page = sortNewest(
            ((pageResult.data ?? []) as Omit<InspectionRow, "datePrecision">[])
              .filter((row) => isUsableInspectionDate(row.inspection_date, today))
              .map(withPrecision),
          );
          const pageDefs = await fetchDeficiencyRows(page.map((row) => row.id));
          walkInspections = sortNewest([...walkInspections, ...page]);
          deficiencies = [...deficiencies, ...pageDefs];
          if (pageDefs.length > 0) break;
        }
      }
    }

    const hiddenDates = light.map((row) => row.inspection_date);
    let hiddenSpan = hiddenVisitYearSpan(hiddenDates, windowStart);
    if (((lightResult.data as unknown[] | null)?.length ?? 0) >= LIGHT_LIST_CAP && allTimeInspections > windowInspections) {
      const spanResult = await readQuery(
        "hidden-year-span",
        db
          .from("inspections")
          .select("oldest:inspection_date.min(), newest:inspection_date.max()")
          .eq("facility_id", facilityId)
          .lt("inspection_date", windowStart)
          .lte("inspection_date", today)
          .not("inspection_date", "is", null),
      );
      const raw = (Array.isArray(spanResult.data) ? spanResult.data[0] : spanResult.data) as unknown;
      const row =
        raw && typeof raw === "object" ? (raw as { oldest?: unknown; newest?: unknown }) : null;
      const queried = hiddenVisitYearSpan(
        [row?.oldest, row?.newest].filter((date): date is string => typeof date === "string"),
      );
      if (queried) hiddenSpan = queried;
    }

    const windowLight = light.filter((row) => inspectionInProfileWindow(row.inspection_date, today));
    // Rows already loaded by readQuery("deficiency-rows"). A failed count or
    // row read throws above and the empty bundle returns null, not [].
    const windowCitationRows = titleCitationRowsFromLoaded({
      countFailed: false,
      windowDeficiencyCount: windowDeficiencies,
      deficiencies,
      inspections: windowLight.map((row) => ({ id: row.id, date: row.inspection_date })),
    });

    clearDbCooldown("profile");
    return {
      displayInspections,
      walkInspections,
      deficiencies,
      light,
      allTimeInspections,
      windowInspections,
      windowComplaints,
      windowTypeA,
      windowTypeB,
      windowDeficiencies,
      allTimeDeficiencies,
      substantiatedWithoutRows,
      olderCitationCount,
      olderCitationDate,
      earliestInspectionDate,
      hiddenOldestYear: hiddenSpan?.oldest ?? null,
      hiddenNewestYear: hiddenSpan?.newest ?? null,
      degradedReasons: [],
      windowCitationRows,
      substantiatedWithoutRowDates,
    };
  } catch (err) {
    const failed = err instanceof ReadFailed ? err : new ReadFailed("inspection-read", err instanceof Error ? err.message : "failed");
    console.error(`[loadFacilityProfile] ${failed.read}:`, failed.message);
    tripDbCooldown(Date.now(), "profile");
    return emptyInspectionBundle([`${failed.read}: ${failed.message}`]);
  }
}

async function fetchInspectionsAndDeficiencies(
  facilityId: string,
  detail: "summary" | "full",
  stateCode?: string | null,
): Promise<ProfileInspectionBundle> {
  const supabase = tryPublicSupabaseClient();
  if (!supabase) return emptyInspectionBundle(["supabase unconfigured"]);
  return readInspectionBundle(
    supabase as unknown as InspectionReadClient,
    facilityId,
    detail,
    stateCode,
  );
}

const OR_REPORT_PAGE = 1000;
const OR_VIOLATION_COLUMNS =
  "id, facility_id, report_number, violation_date, violation_type, level, level_text, allegation, result, rules_violated, rule_codes, findings, detail_status, loaded_at";
const OR_ACTION_COLUMNS =
  "id, facility_id, reference_number, sanction_number, action_type, allegation, effective_date, end_date, description, rules_violated, findings, detail_status, loaded_at";

async function pageOrTable<T>(
  table: "or_violations" | "or_regulatory_actions",
  columns: string,
  facilityId: string,
  dateColumn: string,
): Promise<{ rows: T[]; unavailable: boolean }> {
  const supabase = tryPublicSupabaseClient();
  if (!supabase) return { rows: [], unavailable: false };
  const rows: T[] = [];
  try {
    for (let from = 0; ; from += OR_REPORT_PAGE) {
      const result = await supabase
        .from(table)
        .select(columns)
        .eq("facility_id", facilityId)
        .order(dateColumn, { ascending: false })
        .range(from, from + OR_REPORT_PAGE - 1);
      if (result.error) return { rows: [], unavailable: true };
      const page = (result.data ?? []) as T[];
      rows.push(...page);
      if (page.length < OR_REPORT_PAGE) break;
    }
    return { rows, unavailable: false };
  } catch {
    return { rows: [], unavailable: true };
  }
}

/** Oregon portal tables. A missing table or a failed read shows nothing, never "none". */
async function fetchOrPortalReports(facilityId: string): Promise<{
  violations: OrViolation[];
  actions: OrRegulatoryAction[];
  unavailable: boolean;
}> {
  const [violations, actions] = await Promise.all([
    pageOrTable<OrViolation>("or_violations", OR_VIOLATION_COLUMNS, facilityId, "violation_date"),
    pageOrTable<OrRegulatoryAction>("or_regulatory_actions", OR_ACTION_COLUMNS, facilityId, "effective_date"),
  ]);
  return {
    violations: violations.unavailable ? [] : violations.rows,
    actions: actions.unavailable ? [] : actions.rows,
    unavailable: violations.unavailable || actions.unavailable,
  };
}
async function fetchWaLatestPostedReport(
  facilityId: string,
): Promise<{ report: { posted_month: string; doc_type: string } | null; reason: string | null }> {
  const supabase = tryPublicSupabaseClient();
  if (!supabase) return { report: null, reason: null };
  if (cooldownOpenNow("profile")) {
    return { report: null, reason: "wa-posted-report: database cooldown" };
  }
  try {
    const { data, error } = await supabase.rpc("wa_latest_posted_report", {
      p_facility_id: facilityId,
    });
    if (error) {
      console.error(`[loadFacilityProfile] wa-posted-report: ${error.message}`);
      tripDbCooldown(Date.now(), "profile");
      return { report: null, reason: `wa-posted-report: ${error.message}` };
    }
    if (data == null) return { report: null, reason: null };
    const row = data as { posted_month?: string | null; doc_type?: string | null };
    if (!row.posted_month) return { report: null, reason: null };
    return {
      report: { posted_month: row.posted_month, doc_type: row.doc_type ?? "inspection" },
      reason: null,
    };
  } catch (err) {
    const message = err instanceof Error ? err.message : "failed";
    console.error("[loadFacilityProfile] wa_latest_posted_report threw:", err);
    tripDbCooldown(Date.now(), "profile");
    return { report: null, reason: `wa-posted-report: ${message}` };
  }
}

async function fetchSnapshot(facilityId: string): Promise<SnapshotPayload | null> {
  return fetchFacilitySnapshot(facilityId);
}

// ─────────────────────────────────────────────────────────────────
// Derivations
// ─────────────────────────────────────────────────────────────────

function deriveTimeline(snapshot: SnapshotPayload | null): TimelinePoint[] {
  if (!snapshot) return [];
  // Cap at current month — future entries are data artefacts, not real citations.
  const now = new Date();
  const currentMonth = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
  return snapshot.trajectory_series
    .filter((p) => p.month <= currentMonth)
    .map((p) => ({
      month: p.month,
      facilityScore: p.facility_score,
      peerMedianScore: p.peer_median_score,
      cited: p.facility_score > 0,
      isCurrent: p.month === currentMonth,
    }));
}

const SCOPE_ORDER = ["isolated", "pattern", "widespread"] as const;
const SEV_ORDER = [1, 2, 3, 4] as const;

function deriveScopeSeverityGrid(snapshot: SnapshotPayload | null): ScopeSeverityCell[] {
  const cells: ScopeSeverityCell[] = [];
  if (!snapshot) return cells;

  const lookup = new Map<string, { count: number; tags: string[] }>();
  for (const cell of snapshot.heatmap) {
    lookup.set(`${cell.severity}-${cell.scope}`, {
      count: cell.count,
      tags: cell.tags ?? [],
    });
  }

  for (const sev of SEV_ORDER) {
    for (const scope of SCOPE_ORDER) {
      const key = `${sev}-${scope}`;
      const cell = lookup.get(key) ?? { count: 0, tags: [] };
      cells.push({
        sev: sev as 1 | 2 | 3 | 4,
        scope,
        count: cell.count,
        tags: cell.tags,
      });
    }
  }
  return cells;
}

function deriveRulesCards(
  cfg: StateProfileConfig,
  deficiencies: DeficiencyRow[],
  inspections: InspectionRow[],
): RuleCard[] {
  const inspDateById = new Map<string, string>(
    inspections.map((i) => [i.id, i.inspection_date]),
  );

  return cfg.rulebook.map((rule) => {
    let citedDate: string | null = null;
    if (rule.codePattern) {
      const matches = deficiencies
        .filter((d) => d.code && rule.codePattern!.test(d.code))
        .map((d) => inspDateById.get(d.inspection_id) ?? "")
        .filter(Boolean)
        .sort()
        .reverse();
      citedDate = matches[0] ?? null;
    }
    return { ...rule, citedDate };
  }).sort((a, b) => {
    if (a.citedDate && !b.citedDate) return -1;
    if (!a.citedDate && b.citedDate) return 1;
    return 0;
  });
}

// ─────────────────────────────────────────────────────────────────
// Main export
// ─────────────────────────────────────────────────────────────────

/**
 * Returned when the requested URL maps to a different canonical URL.
 * - `canonicalSlug`: the canonical facility slug (always present)
 * - `canonicalCitySlug`: the canonical city slug; set only when the city-slug
 *    changed (Census Geocoder rewrite). When undefined the caller uses the
 *    current regionSlug so existing clean-slug redirects keep working.
 */
export type FacilityRedirect = {
  kind: "redirect";
  canonicalSlug: string;
  canonicalCitySlug?: string;
};

/** The slug-redirect queries. Tests pass a fake. A read error throws; an empty result is `not_found`. */
export interface SlugLookupClient {
  from(table: string): SlugLookupBuilder;
}

export interface SlugLookupBuilder extends PromiseLike<{
  data: unknown;
  error: { message: string } | null;
}> {
  select(columns: string): SlugLookupBuilder;
  eq(column: string, value: unknown): SlugLookupBuilder;
  in(column: string, values: readonly unknown[]): SlugLookupBuilder;
  like(column: string, pattern: string): SlugLookupBuilder;
  limit(count: number): SlugLookupBuilder;
}

/**
 * Resolve a missing exact slug to a canonical redirect.
 * A timeout, a query error, or the profile cooldown calls connection() and throws
 * so Next does not store a 404. `not_found` is only a read that succeeded and matched nothing.
 */
export async function lookupFacilityRedirect(
  db: SlugLookupClient,
  input: { stateCode: string; citySlug: string; facilitySlug: string },
): Promise<FacilityRedirect | "not_found"> {
  if (cooldownOpenNow("profile")) {
    await connection();
    throw new Error("slug-redirect: database cooldown");
  }

  const statePrefix = input.stateCode.toLowerCase();
  const cityGroup = citySlugGroup(input.stateCode, input.citySlug);
  const prefixed = await db
    .from("facilities")
    .select("slug")
    .eq("state_code", input.stateCode)
    .in("city_slug", cityGroup)
    .eq("publishable", true)
    .like("slug", `${input.facilitySlug}-${statePrefix}%`)
    .limit(2);
  if (prefixed.error) {
    tripDbCooldown(Date.now(), "profile");
    await connection();
    throw new Error(`slug-redirect: ${prefixed.error.message}`);
  }
  const prefixedRows = (prefixed.data ?? []) as Array<{ slug: string }>;
  if (prefixedRows.length === 1) {
    return { kind: "redirect", canonicalSlug: prefixedRows[0].slug };
  }

  const anySuffix = await db
    .from("facilities")
    .select("slug")
    .eq("state_code", input.stateCode)
    .in("city_slug", cityGroup)
    .eq("publishable", true)
    .like("slug", `${input.facilitySlug}-%`)
    .limit(2);
  if (anySuffix.error) {
    tripDbCooldown(Date.now(), "profile");
    await connection();
    throw new Error(`slug-redirect: ${anySuffix.error.message}`);
  }
  const anySuffixRows = (anySuffix.data ?? []) as Array<{ slug: string }>;
  if (anySuffixRows.length === 1) {
    return { kind: "redirect", canonicalSlug: anySuffixRows[0].slug };
  }

  const historical = await db
    .from("facilities")
    .select("city_slug, slug, historical_city_slugs")
    .eq("state_code", input.stateCode)
    .eq("slug", input.facilitySlug)
    .eq("publishable", true)
    .limit(2);
  if (historical.error) {
    tripDbCooldown(Date.now(), "profile");
    await connection();
    throw new Error(`slug-redirect: ${historical.error.message}`);
  }
  const historicalRows = (historical.data ?? []) as Array<{
    city_slug: string;
    slug: string;
    historical_city_slugs: string[];
  }>;
  if (historicalRows.length === 1) {
    const row = historicalRows[0];
    if (cityGroup.some((slug) => row.historical_city_slugs?.includes(slug))) {
      return {
        kind: "redirect",
        canonicalSlug: row.slug,
        canonicalCitySlug: canonicalCitySlug(input.stateCode, row.city_slug),
      };
    }
  }
  return "not_found";
}

const loadFacilityProfileCached = cache(async function loadFacilityProfileCached(
  stateSlug: string,
  regionSlug: string,
  facilitySlug: string,
  /** summary: newest 25 visits. full: every visit in the three-year window, paged. */
  detail: "summary" | "full",
  /** Preview-only. Already resolved by the wrapper. Ignored unless VERCEL_ENV is preview. */
  draft: boolean,
): Promise<FacilityProfile | "not_found" | "unconfigured" | FacilityRedirect> {

  const state = stateFromSlug(stateSlug);
  if (!state) return "not_found";

  const {
    facility: rawFacility,
    error,
    configured,
  } = await fetchFacility(state.code, regionSlug, facilitySlug, draft);

  if (!configured) return "unconfigured";
  if (error) throw new Error(error);

  // Display-time name formatting (comma-inverted articles, all-caps rows).
  // Do not mutate facilities.name in the DB — slugs are derived from the stored name.
  const facility = rawFacility
    ? {
        ...rawFacility,
        name: formatFacilityName(rawFacility.name),
        city_slug: canonicalCitySlug(state.code, rawFacility.city_slug),
      }
    : null;

  // If no exact match, check whether this is a "clean" slug that corresponds to
  // a canonical slug with a state-disambiguation suffix (e.g. ecumen-north-branch
  // → ecumen-north-branch-mn652). Redirect 301 to the canonical URL.
  if (!facility) {
    const supabase = tryPublicSupabaseClient();
    if (!supabase) return "not_found";
    return lookupFacilityRedirect(supabase as unknown as SlugLookupClient, {
      stateCode: state.code,
      citySlug: regionSlug,
      facilitySlug,
    });
  }

  const publicCitySlug = canonicalCitySlug(state.code, facility.city_slug);
  const region = regionFromSlug(stateSlug, publicCitySlug);
  const countyHub = countyRegionContainingCitySlug(state.code, publicCitySlug);

  const [bundle, snapshot, reviewLoad, complianceLoad, waLoad, addressHistory, previousLicenseLoad, costLoad, orReports] =
    await Promise.all([
    fetchInspectionsAndDeficiencies(facility.id, detail, facility.state_code),
    fetchSnapshot(facility.id),
    loadPublishedReviews(facility.id),
    fetchComplianceFlag(facility.id),
    facility.state_code === "WA"
      ? fetchWaLatestPostedReport(facility.id)
      : Promise.resolve({ report: null, reason: null as string | null }),
    loadAddressHistory({
      facilityId: facility.id,
      stateCode: facility.state_code,
      stateSlug: state.slug,
      licenseStatus: facility.license_status,
      licenseStatusDetail: facility.license_status_detail ?? null,
    }),
    loadPreviousLicensesAtAddress({
      id: facility.id,
      stateCode: facility.state_code,
      street: facility.street,
      zip: facility.zip,
      stateSlug: state.slug,
    }),
    loadFacilityCosts([facility.id]),
    isOregon(facility.state_code)
      ? fetchOrPortalReports(facility.id)
      : Promise.resolve({
          violations: [] as OrViolation[],
          actions: [] as OrRegulatoryAction[],
          unavailable: false,
        }),
  ]);
  const reviews = reviewLoad.reviews;
  const complianceFlag = complianceLoad.flag;
  const waPostedReport = waLoad.report;

  const degradedReasons = [
    ...bundle.degradedReasons,
    ...(reviewLoad.reason ? [reviewLoad.reason] : []),
    ...(complianceLoad.reason ? [complianceLoad.reason] : []),
    ...(waLoad.reason ? [waLoad.reason] : []),
    ...(addressHistory.degradedReason ? [addressHistory.degradedReason] : []),
    ...(previousLicenseLoad.degradedReason ? [previousLicenseLoad.degradedReason] : []),
    ...(costLoad.degradedReason ? [costLoad.degradedReason] : []),
  ];
  const recordsDegraded = degradedReasons.length > 0;
  // A snapshot or inspection success clears the profile cooldown. Re-open it
  // when any profile read failed, so the next profile does not query immediately.
  if (recordsDegraded) tripDbCooldown(Date.now(), "profile");

  // The rendered list is the three-year window (25 newest on the profile).
  // Counts below are exact head counts, not the length of that list.
  const today = todayIsoDate();
  const inspections = bundle.displayInspections;
  const hiddenOlderCount = bundle.allTimeInspections - bundle.windowInspections;
  const oldestHiddenYear =
    bundle.light.length > 0
      ? Math.min(...bundle.light.map((row) => new Date(row.inspection_date).getUTCFullYear()))
      : null;

  const deficiencies = bundle.deficiencies;
  const citationSummary = citationSummaryFromCounts(
    {
      windowInspections: bundle.windowInspections,
      windowComplaints: bundle.windowComplaints,
      windowDeficiencies: bundle.windowDeficiencies,
      windowTypeA: bundle.windowTypeA,
      windowTypeB: bundle.windowTypeB,
      substantiatedWithoutRows: bundle.substantiatedWithoutRows,
    },
    facility.state_code,
  );

  // Derive data depth from full history span (not just the visible window)
  const dataDepth: DataDepth = (() => {
    if (bundle.light.length === 0 || oldestHiddenYear === null) return "shallow";
    const currentYear = new Date().getUTCFullYear();
    const spanYears = currentYear - oldestHiddenYear;
    if (spanYears >= 5) return "deep";
    if (spanYears >= 2) return "standard";
    return "shallow";
  })();
  // ─────────────────────────────────────────────────────────────────────────

  // Build deficiency map. Header and comment-only codes are not findings.
  const deficienciesByInspection = new Map<string, DeficiencyRow[]>();
  for (const d of deficiencies) {
    if (!isCountableCitationFor(facility.state_code, d.code)) continue;
    const list = deficienciesByInspection.get(d.inspection_id) ?? [];
    list.push(d);
    deficienciesByInspection.set(d.inspection_id, list);
  }

  const typeACount = citationSummary.typeA;
  const totalDeficiencies = citationSummary.citations;
  const titleCitations = assembleTitleCitations(
    facility.state_code,
    bundle.windowCitationRows,
    bundle.substantiatedWithoutRowDates,
  );
  const lastCitation =
    bundle.walkInspections.find((row) => (deficienciesByInspection.get(row.id) ?? []).length > 0)
      ?.inspection_date ?? null;
  const lastCitationAllTime = lastCitation ?? bundle.olderCitationDate;
  const olderCitation = bundle.olderCitationCount > 0;

  // Per-state config — WA nursing homes get CMS/F-tag config
  const cfg = getStateProfileConfig(state.code, profileFacilityType(facility));

  // ── Narrative validity gate ───────────────────────────────────────────────
  // True when at least one visible inspection has real parsed narrative text.
  // When false we soft-degrade before the profile is stored. Rank fields are
  // removed either way by snapshotForProfile, so they never reach the page.
  const hasRealInspectionText = inspections.some((i) =>
    inspectionHasRealNarrative(i, deficienciesByInspection.get(i.id), facility.state_code),
  );
  const degradedSnapshot: SnapshotPayload | null =
    snapshot && (recordsDegraded || !hasRealInspectionText)
      ? { ...snapshot, grade: null }
      : snapshot;
  // ─────────────────────────────────────────────────────────────────────────

  // A failed citation read must not draw a grade, a trajectory, or a heatmap.
  // Oregon peer numbers are hidden for every home, not only the homes whose
  // attached rows would move the standings.
  const peerHidden = OR_PEER_COMPARISON_HIDDEN && isOregon(facility.state_code);
  const timeline = recordsDegraded || peerHidden ? [] : deriveTimeline(degradedSnapshot);
  const scopeSeverityGrid = recordsDegraded || peerHidden ? [] : deriveScopeSeverityGrid(degradedSnapshot);
  const rulesCards = (
    recordsDegraded ? deriveRulesCards(cfg, [], []) : deriveRulesCards(cfg, deficiencies, bundle.walkInspections)
  ).map((rule) => (recordsDegraded ? { ...rule, citedDate: null } : rule));
  const storedTourQuestions =
    (facility.content as { tour_questions?: string[] } | null)?.tour_questions?.filter((q) => q.trim()) ?? [];

  // Photos — use the gallery array (photo_urls) when populated; fall back to legacy photo_url.
  // User-attributed Google Places photos ("© Google · {photographer}") are suppressed:
  // they carry individual copyright risk. Street View (no photographer name) is retained.
  // TODO Phase 3: replace with operator-submitted photos via "claim your profile".
  const facilityWithGallery = facility as unknown as {
    photo_urls?: string[];
    photo_sources?: Array<{ url: string; source: string; attribution: string }>;
  };
  const rawPhotoUrls = facilityWithGallery.photo_urls;
  const rawPhotoSources = facilityWithGallery.photo_sources;

  const isUserAttributedPlacesPhoto = (src: { source: string; attribution: string }) =>
    // Google Places user-contributed: attribution has a photographer name after "© Google · "
    (src.source === "Google Places" || src.attribution.includes(" · ")) &&
    src.attribution !== "© Google" &&
    src.attribution !== "© Google Street View";

  const allUrls: string[] = Array.isArray(rawPhotoUrls) && rawPhotoUrls.length > 0
    ? rawPhotoUrls.filter(Boolean)
    : facility.photo_url
      ? [facility.photo_url]
      : [];
  const allSources = rawPhotoSources ?? allUrls.map((url) => ({
    url,
    source: "Google Street View",
    attribution: facility.photo_attribution ?? "© Google",
  }));

  // Remove user-attributed Places photos; keep Street View and unattributed.
  const filteredPairs = allUrls
    .map((url, i) => ({ url, src: allSources[i] ?? { url, source: "Google Street View", attribution: "© Google" } }))
    .filter(({ src }) => !isUserAttributedPlacesPhoto(src));

  const photoUrls: string[] = filteredPairs.map((p) => p.url);
  const photoSources = filteredPairs.map((p) => p.src);

  // Map
  const lat = facility.latitude ? parseFloat(facility.latitude) : null;
  const lon = facility.longitude ? parseFloat(facility.longitude) : null;
  const mapboxToken = process.env.NEXT_PUBLIC_MAPBOX_ACCESS_TOKEN ?? null;
  const mapState: MapState | null =
    lat !== null && lon !== null ? { lat, lon, mapboxToken } : null;

  // Navigation
  const backHref = region
    ? `/${state.slug}/${region.slug}`
    : `/${state.slug}/${publicCitySlug}`;
  const backLabel = region ? region.name : facility.city ?? state.name;

  // SEO
  const canonicalUrl = canonicalFor(
    `/${state.slug}/${publicCitySlug}/${facility.slug}`,
  );
  const businessId = `${canonicalUrl}#business`;
  const breadcrumbTrail = [
    { name: "Home", url: canonicalFor("/") },
    { name: state.name, url: canonicalFor(`/${state.slug}`) },
    { name: backLabel, url: canonicalFor(backHref) },
    { name: facilityDisplayName(facility), url: canonicalUrl },
  ];

  const pdfDay = postedMonthToIsoDay(waPostedReport?.posted_month);
  const detailById = new Map(bundle.walkInspections.map((row) => [row.id, row]));
  const visitRows = bundle.light.map((row) => {
    const full = detailById.get(row.id);
    return {
      inspection_date: row.inspection_date,
      inspection_type: full?.inspection_type ?? row.inspection_type,
      is_complaint: (full?.is_complaint ?? row.is_complaint) === true,
      datePrecision: full?.datePrecision ?? ("day" as const),
      raw_data: full?.raw_data ?? {
        inspection_type_raw: row.inspection_type_raw,
        survey_category: row.survey_category,
        survey_subtype: row.survey_subtype,
        full_book_type: row.full_book_type,
        visit_sequence: row.visit_sequence,
      },
    };
  });
  const derivedLastInspection = latestInspectionDate([
    ...bundle.light.map((row) => row.inspection_date),
    facility.last_inspection_date,
    pdfDay,
  ]);
  facility.last_inspection_date = derivedLastInspection;
  const { latestVisit, latestInspection, latestComplaint } = resolveProfileVisits({
    stateCode: facility.state_code,
    inspections: visitRows,
    waPostedReport,
    derivedLastInspection,
  });
  // Washington must not reuse a complaint month from the facility column or
  // from derivedLastInspection. Other states keep the previous fallback.
  const lastNonComplaintInspection =
    facility.state_code === "WA"
      ? null
      : visitRows.find(
          (row) =>
            row.is_complaint === false && inspectionInProfileWindow(row.inspection_date, today),
        )?.inspection_date ?? derivedLastInspection;
  const reviewedOn =
    facility.state_code === "WA"
      ? latestInspection?.date ?? null
      : latestVisit?.date ?? lastNonComplaintInspection;
  const licenseRecordUrl = regulatorLicensePageFor(facility.state_code, facility.license_number);
  const acceptanceTier = dementiaAcceptanceTier(facility);
  const careBasis = {
    ...memoryCareBasis({
      ...facility,
      serves_memory_care: facility.serves_memory_care,
      caCitationTexts: deficiencies.flatMap((d) =>
        [d.code, d.description, d.inspector_narrative].filter(
          (value): value is string => !!value?.trim(),
        ),
      ),
    }),
    ...(licenseRecordUrl ? { sourceUrl: licenseRecordUrl } : {}),
  };
  const visitForTour = latestVisit;
  const windowLight = bundle.light.filter((row) =>
    inspectionInProfileWindow(row.inspection_date, today),
  );
  const visitKinds = summarizeVisitKinds(
    windowLight.map((row) => ({
      is_complaint: row.is_complaint === true,
      inspection_type: row.inspection_type,
      source_agency: row.source_agency,
      raw_data: {
        inspection_type_raw: row.inspection_type_raw,
        survey_category: row.survey_category,
        survey_subtype: row.survey_subtype,
        full_book_type: row.full_book_type,
        visit_sequence: row.visit_sequence,
      },
    })),
  );
  // Washington keeps a complaint investigation out of the inspection count.
  // The headline there still uses the complaint flag. Other states name a
  // second official kind instead of calling that visit a complaint alone.
  const splitVisitKinds = facility.state_code !== "WA" && windowLight.length === bundle.windowInspections;
  const combinedNote = splitVisitKinds
    ? combinedVisitNote(visitKinds.combined, visitKinds.alsoPhrase, visitKinds.alsoSingular)
    : null;
  const tourQuestions = freshenTourQuestions(storedTourQuestions, {
    agencyShort: cfg.agencyShort,
    stateCode: facility.state_code,
    lastVisitLabel: visitForTour
      ? formatRecordDate(visitForTour.date, visitForTour.precision)
      : null,
    lastVisitIsComplaint: visitForTour?.isComplaint ?? false,
    lastVisitKind: visitForTour ? withArticle(visitForTour.kindLabel) : null,
    complaintsInWindow: splitVisitKinds ? visitKinds.complaintOnly : bundle.windowComplaints,
    combinedInWindow: splitVisitKinds ? visitKinds.combined : 0,
    combinedAlsoPhrase: splitVisitKinds ? visitKinds.alsoPhrase : null,
    combinedAlsoSingular: splitVisitKinds ? visitKinds.alsoSingular : null,
    windowCitations: totalDeficiencies,
    basisRecorded: careBasis.recorded,
    inspectionRows: bundle.allTimeInspections,
  });
  const faqName = facilityDisplayName(facility);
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
  const draftCohorts =
    draft && degradedSnapshot?.peer_set.layer !== "overall" && degradedSnapshot?.peer_set.layer !== "nursing"
      ? await loadDraftCohortCounts({
          stateCode: facility.state_code,
          beds: facility.beds,
          servesMemoryCare: nursingHome ? false : facility.serves_memory_care === true,
          facilityId: facility.id,
          stateName: state.name,
          nursing: nursingHome,
        })
      : null;
  const copySeverity = snapshotSeverityForCopyFromSnapshot(degradedSnapshot, {
    beds: facility.beds,
    noInspectionData: !hasAnyInspection(bundle.allTimeInspections),
    draft: Boolean(draftCohorts),
  });
  const faqPairs = recordsDegraded
    ? []
    : buildFacilityFaqPairs({
    facilityName: faqName,
    stateName: state.name,
    stateCode: state.code,
    publishesSeverityScale: regulatorPublishesSeverityScale(
      state.code,
      cfg.scopeSeverityScale,
    ),
    severityScope: cfg.scopeSeverityScale ?? null,
    severityFullyMeasured:
      bundle.windowDeficiencies > 0 &&
      deficiencies.length === bundle.windowDeficiencies &&
      deficiencies.every((row) =>
        citationCarriesScaleValue(state.code, row, cfg.scopeSeverityScale),
      ),
    complaintCount: facility.state_code === "WA" ? bundle.windowComplaints : 0,
    pageUrl: canonicalUrl,
    inspectionCount: citationSummary.inspections,
    deficiencyCount: totalDeficiencies,
    heldCount: bundle.allTimeDeficiencies,
    olderCitation,
    lastCitationDate: lastCitationAllTime,
    earliestInspectionDate: bundle.earliestInspectionDate,
    countsCoverThreeYears: countsCoverProfileWindow(facility.state_code, hiddenOlderCount),
    lastInspectionDate: latestInspection?.date ?? null,
    lastInspectionType: latestInspection?.type ?? null,
    lastInspectionIsComplaint: latestInspection?.isComplaint ?? false,
    lastInspectionLabel: latestInspection?.kindLabel ?? null,
    lastInspectionPrecision: latestInspection?.precision ?? "day",
    lastComplaintDate: latestComplaint?.date ?? null,
    lastComplaintPrecision: latestComplaint?.precision,
    seriousFindings: seriousFindingCounts(deficiencies, cfg.formatSeverityTag),
    classTypeACount: facility.state_code === "CA" ? citationSummary.typeA : undefined,
    severityValue: peerHidden ? null : copySeverity.value,
    severityPeerMedian: peerHidden ? null : copySeverity.peerMedian,
    peerSentence:
      peerHidden || !hasAnyInspection(bundle.allTimeInspections)
        ? null
        : draftCohorts?.peerSentence ?? null,
    peerWindowMonths: cfg.inspectionWindowMonths,
    beds: facility.beds,
    memoryCareLabel: careBasis.label,
    memoryCareRecorded: nursingHome ? false : careBasis.recorded,
    servesMemoryCare:
      facility.state_code === "WA"
        ? acceptanceTier === "memory-care"
        : facility.serves_memory_care,
    acceptsDementiaAnswer:
      acceptanceTier === "confirmed-accepts" ? waToldUsFaqAnswer(faqName) : null,
    dementiaCredentialAnswer:
      acceptanceTier === "credential" ? waCredentialFaqAnswer(faqName) : null,
    orAcceptsMedicaid: facility.or_accepts_medicaid,
    caAlwListedAsOf: facility.ca_alw_listed_as_of,
    mcDesignationType: facility.mc_designation_type,
    secureBeds: facility.secure_beds,
    waMemoryCareCertified: facility.wa_memory_care_certified,
    mcProgramQuote: facility.mc_program_quote,
    mcReviewNotes: facility.mc_review_notes,
    inspectionRows: bundle.allTimeInspections,
    licenseNumber: facility.license_number,
    licenseUrl: careBasis.sourceUrl,
    previousLicenseUrl:
      facility.state_code === "WA"
        ? priorWaDshsFormsUrl(
            facility.slug,
            facility.license_number,
            facility.wa_facility_type,
          )
        : null,
    regulatorName: careBasis.regulator,
    regulatorAbbr: cfg.agencyShort,
  });

  // Predecessor visits stay off this graph. citationCount and the last
  // inspection are this license only.
  const jsonLd: object[] = [
    buildLocalBusinessForFacility(facility, state, {
      canonicalUrl,
      reviews: reviews.length ? reviews : undefined,
      extras: recordsDegraded
        ? { recordsUnavailable: true }
        : {
        citationCount: totalDeficiencies,
        inspectionCount: citationSummary.inspections,
        lastInspectionDate: reviewedOn,
        regulatorAbbr: cfg.agencyShort,
        heldCount: bundle.allTimeDeficiencies,
        olderCitation,
        lastCitationDate: lastCitationAllTime,
        earliestInspectionDate: bundle.earliestInspectionDate,
        inspectionRows: bundle.allTimeInspections,
        severityValue: peerHidden ? null : copySeverity.value,
        severityPeerMedian: peerHidden ? null : copySeverity.peerMedian,
        peerSentence:
          peerHidden || !hasAnyInspection(bundle.allTimeInspections)
            ? null
            : draftCohorts?.peerSentence ?? null,
        windowMonths: cfg.inspectionWindowMonths,
      },
      memoryCare: careBasis,
    }),
    buildBreadcrumbList(breadcrumbTrail),
    // Fix 1: MedicalWebPage + reviewedBy — previously missing from facility profiles
    buildFacilityMedicalWebPage({
      name: `${facility.name} — StarlynnCare`,
      url: canonicalUrl,
      lastReviewed: reviewedOn,
      datePublished: new Date(facility.created_at).toISOString(),
      dateModified: (() => {
        const updatedAt = new Date(facility.updated_at).getTime();
        const inspectedAt = reviewedOn ? new Date(`${reviewedOn}T12:00:00Z`).getTime() : 0;
        return new Date(Math.max(updatedAt, inspectedAt)).toISOString();
      })(),
    }),
    ...reviews.map((r) => buildReviewSchema(r, businessId)),
  ];
  if (faqPairs.length) jsonLd.push(buildFaqSchemaFromPairs(faqPairs, canonicalUrl));

  return {
    facility,
    degraded: recordsDegraded,
    degradedReasons,
    state,
    region,
    county: countyHub ? { name: countyHub.name, slug: countyHub.slug } : null,
    cfg,

    inspections,
    recordInspections: bundle.walkInspections,
    gateInspections: bundle.light.map((row) => {
      const full = detailById.get(row.id);
      return {
        date: row.inspection_date,
        sourceUrl: full?.source_url ?? row.source_url,
        citationCount: full?.total_deficiency_count ?? row.total_deficiency_count,
        visitId:
          full?.source_event_id?.trim() ||
          full?.raw_data?.co_event_id?.trim() ||
          row.source_event_id?.trim() ||
          row.co_event_id?.trim() ||
          null,
      };
    }),
    deficienciesByInspection,
    totals: {
      inspections: citationSummary.inspections,
      deficiencies: totalDeficiencies,
      allTimeDeficiencies: bundle.allTimeDeficiencies,
      typeA: typeACount,
      typeB: citationSummary.typeB,
      other: citationSummary.other,
      substantiatedWithoutRows: citationSummary.substantiatedWithoutRows,
      lastCitation,
      lastCitationAllTime,
      olderCitation,
      earliestInspectionDate: bundle.earliestInspectionDate,
      inspectionRows: bundle.allTimeInspections,
      citationsByInspection: titleCitations?.citationsByInspection ?? null,
      citationsByYear: titleCitations?.citationsByYear ?? null,
    },
    complianceFlag,
    hiddenOlderCount,
    olderWindowVisits: Math.max(0, bundle.windowInspections - inspections.length),
    windowComplaints: bundle.windowComplaints,
    combinedVisitNote: combinedNote,
    oldestHiddenYear,
    hiddenOldestYear: bundle.hiddenOldestYear,
    hiddenNewestYear: bundle.hiddenNewestYear,
    dataDepth,
    limitedHistory: bundle.windowInspections < 4,
    visibilityTier: "free" as InspectionVisibilityTier,

    hasRealInspectionText,
    snapshot: snapshotForProfile(hideOrPeerMetrics(degradedSnapshot, facility.state_code), facility.state_code),
    draftCohorts: peerHidden ? null : draftCohorts,
    orViolations: orReports.violations,
    orRegulatoryActions: orReports.actions,
    orReportsUnavailable: orReports.unavailable,
    orCitationClaimsWithheld: orHomeWithholdsCitationClaims({ state: facility.state_code }),
    timeline,
    scopeSeverityGrid,

    rulesCards,
    tourQuestions,
    memoryCareBasis: careBasis,
    faqPairs,
    latestVisit,
    latestInspection,
    latestComplaint,

    reviews,
    photoUrls,
    photoSources,
    mapState,

    canonicalUrl,
    backHref,
    backLabel,
    breadcrumbTrail,
    jsonLd: finalizeJsonLd(jsonLd),

    waMcSignals:
      facility.state_code === "WA"
        ? {
            memoryCare: facility.wa_memory_care_certified ?? false,
            sdcp: Boolean(facility.wa_earc_sdc_contracted || facility.wa_dementia_care_contract),
            acceptsDementia: acceptanceTier === "confirmed-accepts",
            dementiaCredential: acceptanceTier === "credential",
            cmsOverallRating: facility.cms_overall_rating ?? null,
          }
        : null,

    orMcSignals:
      facility.state_code === "OR"
        ? {
            mceEndorsed: facility.mce_endorsed ?? false,
            mceEvidence: facility.mce_evidence ?? null,
            afhClass: facility.afh_class ?? null,
            enhancedOversight: facility.enhanced_oversight ?? false,
            unendorsedMcViolation: facility.unendorsed_mc_violation ?? false,
          }
        : null,

    isAfhResidential: facility.wa_afh_residential_flag === true,
    previousFacilitiesAtAddress: addressHistory.previousFacilities,
    addressSuccessor: addressHistory.successor,
    previousLicenses: previousLicenseLoad.licenses,
    costRows: costLoad.rows,
  };
});

/**
 * One profile per request. The cached function takes strings and a boolean
 * so React's `cache()` hits when metadata and the page both ask for it.
 * An object argument would miss, because `cache()` uses `Object.is`.
 */
export function loadFacilityProfile(params: {
  stateSlug: string;
  regionSlug: string;
  facilitySlug: string;
  /** summary: newest 25 visits. full: every visit in the three-year window, paged. */
  detail?: "summary" | "full";
  /** Preview-only. Ignored unless VERCEL_ENV is preview. */
  draft?: boolean;
}): Promise<FacilityProfile | "not_found" | "unconfigured" | FacilityRedirect> {
  const detail = params.detail ?? "summary";
  const draft = params.draft === true && draftPreviewEnabled();
  return loadFacilityProfileCached(
    params.stateSlug,
    params.regionSlug,
    params.facilitySlug,
    detail,
    draft,
  );
}
