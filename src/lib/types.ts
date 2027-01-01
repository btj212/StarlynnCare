/**
 * Hand-written types mirroring StarlynnCare schema (supabase/migrations/0001_init.sql).
 * Regenerate from Supabase later if desired.
 */

export type StateConfidence = "high" | "medium" | "low";

/**
 * Which inspection history tier is visible on the page.
 * Free: last 3 years. Premium: full history.
 * Governs the display filter in loadFacilityProfile.ts — DB is always complete.
 */
export type InspectionVisibilityTier = "free" | "premium";

/**
 * Depth of historical inspection coverage for a facility.
 * Derived from the total number of years spanned by ingested inspections.
 * Used for premium upsell copy and data-quality badges.
 *   shallow  — < 2 years of records
 *   standard — 2–5 years of records
 *   deep     — 5+ years of records
 */
export type DataDepth = "shallow" | "standard" | "deep";

export interface State {
  id: number;
  code: string;
  name: string;
  scraper_name: string | null;
  last_successful_scrape: string | null;
  confidence: StateConfidence | null;
  sla_days: number | null;
  notes: string | null;
}

export type OwnershipType = "for-profit" | "non-profit" | "government";

/**
 * The CA regulatory or signal basis for a memory-care classification.
 * Mirrors the CHECK constraint on facilities.ca_memory_care_designation_basis.
 */
export type CaMemoryCareDesignationBasis =
  | "self_identified"
  | "dementia_training_compliance"
  | "secured_perimeter"
  | "hospice_waiver"
  | "multiple";

export type CareCategory =
  | "rcfe_memory_care"
  | "rcfe_general"
  | "alf_memory_care"
  | "alf_general"
  | "snf_general"
  | "snf_dementia_scu"
  | "ccrc"
  | "unknown";

export interface Facility {
  id: string;
  state_code: string;
  name: string;
  cms_id: string | null;
  license_number: string | null;
  license_type: string | null;
  street: string | null;
  city: string | null;
  zip: string | null;
  /** Generic county name. PA ingest left some homes null here with the name in wa_county. */
  county?: string | null;
  city_slug: string;
  slug: string;
  beds: number | null;
  facility_type: string | null;
  /** Oregon roster type, AFH or RCF. Empty means the ODHS type is unknown. */
  or_facility_type?: string | null;
  certification_type: string | null;
  operator_name: string | null;
  management_company: string | null;
  ownership_type: OwnershipType | null;
  phone: string | null;
  /** Operator-supplied phone, shown instead of `phone`. Never written by ingest (migration 0075). */
  phone_override?: string | null;
  /**
   * DBA / consumer-facing name when different from the legal license name.
   * Migration 0077. Null until a sourced alias is filled — never invent one.
   */
  marketing_name?: string | null;
  /** Extra search aliases. Empty until sourced. Migration 0077. */
  name_aliases?: string[] | null;
  website: string | null;
  cms_star_rating: number | null;
  /**
   * Stale for every state except MN. Public pages and the API derive
   * max(inspection_date) from inspection rows instead of reading this column.
   */
  last_inspection_date: string | null;
  latitude: string | null;
  longitude: string | null;
  source_url: string | null;
  created_at: string;
  updated_at: string;

  // Added in migration 0002_alameda_beachhead.sql
  care_category: CareCategory;
  serves_memory_care: boolean;
  memory_care_designation: string | null;
  license_status: string | null;
  /** The state lists the license as under appeal. Pennsylvania only so far. */
  license_under_appeal?: boolean | null;
  license_expiration: string | null;
  /** Regulator wording, or an Arizona successor note. See addressSuccessor.ts. */
  license_status_detail?: string | null;
  initial_license_date?: string | null;
  license_closed_date?: string | null;
  publishable: boolean;
  /** Set after the state document list has been read. Null means not checked yet. */
  state_records_checked_at?: string | null;

  /**
   * CA-specific: the regulatory or signal basis for the memory-care classification.
   * NULL means the signal exists but the basis is not yet resolved.
   * Added in migration 0013_mc_designation_basis.sql
   */
  ca_memory_care_designation_basis: CaMemoryCareDesignationBasis | null;
  ca_cdss_client_served?: string[] | null;
  ca_cdss_client_served_checked_at?: string | null;

  /** TX HHSC scaffold — migration 0014_tx_scaffold_columns.sql */
  tx_license_class?: string | null;
  tx_alzheimer_certified?: boolean | null;
  tx_alzheimer_cert_no?: string | null;

  // Added in migration 0008_capacity_tier_and_mc_disclosure.sql
  /**
   * Derived from beds: 'small' (≤6), 'medium' (7–49), 'large' (50+), 'unknown'.
   * Generated column — never write directly.
   */
  capacity_tier: "small" | "medium" | "large" | "unknown";
  /**
   * True if the facility has filed a §1569.627 dementia-care disclosure with CDSS,
   * or been confirmed via §87705/§87706 citation scan.
   * UI: mcSignal = memory_care_disclosure_filed || serves_memory_care.
   */
  memory_care_disclosure_filed: boolean;
  /** Provenance string for memory_care_disclosure_filed. */
  memory_care_disclosure_source: string | null;
  /**
   * Pennsylvania: null, "Secure Dementia Care Unit", or "Special Care".
   * Washington tier 2b: "accepts_dementia_no_secured_unit". That value is
   * not memory care and not a secured unit.
   */
  mc_designation_type?: string | null;
  il_dementia_program_flag?: boolean | null;
  mn_dementia_care_licensed?: boolean | null;
  mo_alzheimer_scu?: boolean | null;
  /** DHSS level of care (ALF, RCF, ALF**). Display only; never invent. */
  mo_level_of_care?: string | null;
  az_memory_care_endorsed?: boolean | null;
  /** ADHS care level: Directed Care, Personal Care, or Supervisory Care. */
  az_license_level?: string | null;
  /**
   * Level-2 Arizona memory-care program confirmation for this exact address.
   * Migration 0078. Null until checked. Never written by ingest. Does not
   * change publishable / listed / sitemap state.
   */
  mc_program_confirmed?: boolean | null;
  mc_program_source_url?: string | null;
  mc_program_quote?: string | null;
  /** Source note for a Washington tier 2b designation. Not a memory-care signal. */
  mc_review_notes?: string | null;
  mc_program_checked_at?: string | null;

  // Added in migration 0004_facility_photos.sql
  photo_url: string | null;
  photo_attribution: string | null;

  // WA-specific columns — migration 0019_wa_directory_columns.sql + 0029_wa_universe.sql
  wa_facility_type?: string | null;
  /** Colorado care setting. ALR is CDPHE assisted living. NH is a CMS nursing home. */
  co_care_setting?: "ALR" | "NH" | null;
  /** WA directory county. PA ingest reused this column for 73 homes whose county is otherwise null. */
  wa_county?: string | null;
  tx_county?: string | null;
  wa_dementia_care_contract?: boolean | null;
  wa_memory_care_certified?: boolean | null;
  wa_earc_sdc_contracted?: boolean | null;
  wa_dementia_specialty?: boolean | null;
  /** DSHS contract labels from the ALF advanced lookup (e.g. Specialized Dementia Care). */
  wa_contract_types?: string[] | null;
  /**
   * Prior city_slug values after a Census physical-city rewrite.
   * For WA this is the DSHS LocationCity (Tacoma, Renton, Spokane) that the
   * neighborhood CDP (Parkland, Fairwood) replaced. Used for address display.
   */
  historical_city_slugs?: string[] | null;
  /** True for Adult Family Homes: triggers privacy-aware display (no street view, no photos). */
  wa_afh_residential_flag?: boolean | null;
  cms_ccn?: string | null;
  cms_overall_rating?: number | null;
  geo_archived_at?: string | null;

  // OR-specific columns — migration 0033_or_universe.sql
  external_id?: string | null;
  detail_url_id?: string | null;
  /** Adult Foster Home class (1/2/3) from OR portal detail page. Null for non-AFH. */
  afh_class?: number | null;
  /**
   * ORS 443.886 Memory Care Endorsement.
   * The site reads this column only. `or_memory_care_endorsed` is a scraper
   * leftover and is never selected in TypeScript.
   */
  mce_endorsed?: boolean | null;
  /** Provenance for mce_endorsed: "CSS portal" | "PRA list" | "name match". */
  mce_evidence?: string | null;
  /** APD Enhanced Oversight & Supervision program. */
  enhanced_oversight?: boolean | null;
  /** Oregon roster flag. Null means the roster did not say. */
  or_accepts_medicaid?: boolean | null;
  /** Date of the DHCS Assisted Living Waiver list that includes this CA home. Null when not matched. */
  ca_alw_listed_as_of?: string | null;
  /** Utah locked-unit beds. Pennsylvania also stores a count; the secured-unit FAQ uses the PA designation string. */
  secure_beds?: number | null;
  /** ORS 443.886(6): facility markets as memory care without holding MCE endorsement. */
  unendorsed_mc_violation?: boolean | null;
  // facilities.has_inspection_text — migration 0026_facility_data_quality.sql
  has_inspection_text?: boolean | null;

  // facilities.content jsonb — populated by scrapers/generate_content.py.
  // Schema reflects current pipeline output (migration 0007 stripped legacy
  // intro/headline/neighborhood fields). `tour_questions` is the only
  // user-facing field rendered today.
  content: {
    /** Tailored tour-prep prompts (3 per facility), rendered in § 05 · Tour Prep. */
    tour_questions?: string[];
    /** Optional clinical/operational summary used by older ingest runs; not surfaced today. */
    what_families_should_know?: string;
    /** ISO timestamp of last LLM generation. */
    generated_at?: string;
    /** LLM model identifier used for generation. */
    model?: string;
    /**
     * Deploy-safe DBA hook until migration 0077 is applied.
     * Same rule as facilities.marketing_name: never invent.
     */
    marketing_name?: string | null;
    name_aliases?: string[] | null;
  } | null;
}

export type InspectionType =
  | "standard"
  | "complaint"
  | "follow-up"
  | "focused"
  | string;

export interface Inspection {
  id: string;
  facility_id: string;
  inspection_date: string;
  inspection_type: string | null;
  is_complaint: boolean;
  complaint_id: string | null;
  total_deficiency_count: number | null;
  civil_money_penalty_total: string | null;
  special_focus: boolean;
  source_url: string;
  source_agency: string;
  scrape_run_id: string | null;
  raw_data: Record<string, unknown> | null;
  created_at: string;
}

export type DeficiencyScope = "isolated" | "pattern" | "widespread";

export interface Deficiency {
  id: string;
  inspection_id: string;
  ftag: string | null;
  code: string | null;
  category: string | null;
  scope: DeficiencyScope | null;
  severity: number | null;
  scope_severity_code: string | null;
  class: string | null;
  immediate_jeopardy: boolean;
  substandard_quality_of_care: boolean;
  is_repeat: boolean;
  description: string | null;
  inspector_narrative: string | null;
  harm_description: string | null;
  residents_affected: number | null;
  plan_of_correction: string | null;
  poc_deadline: string | null;
  cited_date: string | null;
  corrected_date: string | null;
  status: string | null;
  civil_money_penalty: string | null;
  /** Verbatim regulator severity label when differing from normalized `severity` int — migration 0014 */
  state_severity_raw?: string | null;
  created_at: string;
}

/** A row from or_violations. Shown as its own dated list, never under a visit. */
export interface OrViolation {
  facility_id: string;
  report_number: string | null;
  violation_date: string | null;
  violation_type: string | null;
  level: number | null;
  level_text: string | null;
  allegation: string | null;
  result: string | null;
  rules_violated: string | null;
  rule_codes: string | null;
  findings: string | null;
  detail_status: string | null;
  loaded_at: string | null;
}

/**
 * A row from or_regulatory_actions. end_date null means the portal shows
 * no end date. It is not read as ended or as ongoing.
 */
export interface OrRegulatoryAction {
  facility_id: string;
  reference_number: string | null;
  sanction_number: string | null;
  action_type: string | null;
  allegation: string | null;
  effective_date: string | null;
  end_date: string | null;
  description: string | null;
  rules_violated: string | null;
  findings: string | null;
  detail_status: string | null;
  loaded_at: string | null;
}

export type ScrapeRunStatus = "running" | "success" | "partial" | "failed";

export interface ScrapeRun {
  id: string;
  state_code: string;
  scraper_name: string;
  started_at: string;
  completed_at: string | null;
  status: ScrapeRunStatus;
  records_found: number | null;
  records_new: number | null;
  records_updated: number | null;
  error_log: string | null;
  evaluator_result: Record<string, unknown> | null;
  repair_attempted: boolean;
  repair_result: Record<string, unknown> | null;
}

export type ContentRunStatus =
  | "running"
  | "passed"
  | "failed_quality_gate"
  | "error";

export interface ContentRun {
  id: string;
  facility_id: string;
  started_at: string;
  completed_at: string | null;
  status: ContentRunStatus;
  quality_gate_result: Record<string, unknown> | null;
  generated_content: Record<string, unknown> | null;
  published: boolean;
}

/** Fields commonly selected for list cards */
export type FacilityListRow = Pick<
  Facility,
  | "id"
  | "name"
  | "city"
  | "city_slug"
  | "slug"
  | "cms_star_rating"
  | "beds"
  | "last_inspection_date"
  | "care_category"
  | "serves_memory_care"
  | "memory_care_designation"
  | "publishable"
  | "capacity_tier"
  | "memory_care_disclosure_filed"
>;
