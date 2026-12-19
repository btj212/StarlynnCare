import type { ListFacility } from "@/components/facility/FacilityListClient";
import type {
  CityHubDeficiencyRow,
  CityHubInspectionRow,
  HubFacilityRow,
} from "@/lib/city-hub/loadCityHubSource";
import { listCareChip } from "@/lib/city-hub/careSetting";
import {
  CA_ACCEPTS_DEMENTIA_CHIP,
  CONFIRMED_ACCEPTS_CHIP,
  DEMENTIA_CREDENTIAL_CHIP,
} from "@/lib/facility/memoryCareBasis";
import { listLicenseLabel } from "@/lib/city-hub/licenseLabel";
import { displayMunicipality } from "@/lib/city-hub/municipality";
import { isSeriousCityFinding } from "@/lib/city-hub/stats";
import { contentAliasFields } from "@/lib/facility/aliases";
import { formatFacilityName } from "@/lib/facility/displayName";
import { dementiaAcceptanceTier, memoryCareBasis } from "@/lib/facility/memoryCareBasis";
import { isCountableCitationFor } from "@/lib/facility/orHold";
import { gateApplies, headlineLabel } from "@/lib/quality/gate";
import { isUsableInspectionDate } from "@/lib/data/inspectionDates";
import { canonicalCitySlug } from "@/lib/redirects/saintCityAliases";
import { displayCityName } from "@/lib/resolveListingRegion";
import type { CareCategory } from "@/lib/types";

/**
 * Per-home inspection and citation counts for a hub's cards. The city hub and
 * the memory care list pages share this, so a home shows the same numbers on
 * both. Counting rules are the city hub's: usable dates only, countable
 * citations only, serious by `isSeriousCityFinding`.
 */
export type HubFacilityCounts = {
  inspCountByFac: Map<string, number>;
  recentInspCountByFac: Map<string, number>;
  inspFacMap: Map<string, string>;
  totalCitByFac: Map<string, number>;
  seriousCitByFac: Map<string, number>;
  unclassifiedCitByFac: Map<string, number>;
};

export function hubFacilityCounts(
  stateCode: string,
  inspections: ReadonlyArray<Pick<CityHubInspectionRow, "id" | "facility_id" | "inspection_date">>,
  deficiencies: ReadonlyArray<Pick<CityHubDeficiencyRow, "inspection_id" | "class" | "severity" | "code">>,
  cutoff3yStr: string,
): HubFacilityCounts {
  const inspCountByFac = new Map<string, number>();
  const recentInspCountByFac = new Map<string, number>();
  const inspFacMap = new Map<string, string>();
  for (const i of inspections) {
    if (!isUsableInspectionDate(i.inspection_date)) continue;
    inspCountByFac.set(i.facility_id, (inspCountByFac.get(i.facility_id) ?? 0) + 1);
    inspFacMap.set(i.id, i.facility_id);
    if (i.inspection_date >= cutoff3yStr) {
      recentInspCountByFac.set(i.facility_id, (recentInspCountByFac.get(i.facility_id) ?? 0) + 1);
    }
  }

  const totalCitByFac = new Map<string, number>();
  const seriousCitByFac = new Map<string, number>();
  const unclassifiedCitByFac = new Map<string, number>();
  for (const d of deficiencies) {
    const fid = inspFacMap.get(d.inspection_id);
    if (!fid) continue;
    if (!isCountableCitationFor(stateCode, d.code)) continue;
    totalCitByFac.set(fid, (totalCitByFac.get(fid) ?? 0) + 1);
    // Type A class OR severity >= 3 — handles whichever field the ingest populates.
    if (isSeriousCityFinding(d, stateCode)) {
      seriousCitByFac.set(fid, (seriousCitByFac.get(fid) ?? 0) + 1);
    }
    if (d.class === null && d.severity === null) {
      unclassifiedCitByFac.set(fid, (unclassifiedCitByFac.get(fid) ?? 0) + 1);
    }
  }
  return {
    inspCountByFac,
    recentInspCountByFac,
    inspFacMap,
    totalCitByFac,
    seriousCitByFac,
    unclassifiedCitByFac,
  };
}

/**
 * The card's chip follows the one memory care rule (MEMORY.md 2026-12-15):
 * a memory care chip only when the home carries the label, so the hub's lead
 * count, its title count and its cards agree. The Washington dementia tiers
 * are not memory care and keep their own chips. A labeled home whose basis
 * has no state-specific wording (a logged review) shows "Memory care";
 * Washington keeps its own tier logic and shows no generic chip.
 */
export function memoryCareCardChip(
  row: { serves_memory_care: boolean | null },
  stateCode: string,
  chip: string | null,
): string | null {
  if (chip === CONFIRMED_ACCEPTS_CHIP || chip === DEMENTIA_CREDENTIAL_CHIP) return chip;
  // A 983 home that also carries the memory care label shows "Memory care".
  if (chip === CA_ACCEPTS_DEMENTIA_CHIP) {
    return row.serves_memory_care === true ? "Memory care" : chip;
  }
  if (row.serves_memory_care !== true) return null;
  if (chip) return chip;
  return stateCode.toUpperCase() === "WA" ? null : "Memory care";
}

/** One hub card. Moved from the city hub page; the chip follows memoryCareCardChip. */
export function toHubListFacility(
  f: HubFacilityRow,
  stateCode: string,
  counts: HubFacilityCounts,
): ListFacility {
    const basisInput = {
      state_code: stateCode,
      memory_care_disclosure_source: f.memory_care_disclosure_source,
      ca_cdss_client_served: f.ca_cdss_client_served ?? null,
      mc_designation_type: f.mc_designation_type,
      mce_endorsed: f.mce_endorsed,
      wa_memory_care_certified: f.wa_memory_care_certified,
      wa_earc_sdc_contracted: f.wa_earc_sdc_contracted,
      wa_dementia_care_contract: f.wa_dementia_care_contract,
      wa_dementia_specialty: f.wa_dementia_specialty,
      wa_facility_type: f.wa_facility_type,
      wa_contract_types: f.wa_contract_types,
      mc_program_confirmed: f.mc_program_confirmed,
      mc_program_source_url: f.mc_program_source_url,
      mc_program_quote: f.mc_program_quote,
      mc_review_notes: f.mc_review_notes,
      tx_alzheimer_certified: f.tx_alzheimer_certified,
      il_dementia_program_flag: f.il_dementia_program_flag,
      mn_dementia_care_licensed: f.mn_dementia_care_licensed,
      mo_alzheimer_scu: f.mo_alzheimer_scu,
      az_memory_care_endorsed: f.az_memory_care_endorsed,
      az_mc_subclass: f.az_mc_subclass,
      az_license_level: f.az_license_level,
      license_type: f.license_type,
      secure_beds: f.secure_beds,
    };
    const basis = memoryCareBasis(basisInput);
    const tier = dementiaAcceptanceTier(basisInput);
    const muni = displayMunicipality({
      stateCode: stateCode,
      zip: f.zip,
      name: f.name,
      citySlug: f.city_slug,
    });
    return {
      id: f.id,
      name: formatFacilityName(f.name),
      city: muni?.name ?? displayCityName(f.city, f.city_slug),
      street: f.street,
      zip: f.zip,
      city_slug: canonicalCitySlug(stateCode, f.city_slug),
      slug: f.slug,
      beds: f.beds,
      care_category: f.care_category as CareCategory,
      photo_url: f.photo_url,
      capacity_tier: f.capacity_tier,
      serves_memory_care: f.serves_memory_care,
      memory_care_disclosure_filed: f.memory_care_disclosure_filed,
      tx_alzheimer_certified: Boolean(f.tx_alzheimer_certified),
      inspections: counts.inspCountByFac.get(f.id) ?? 0,
      total_citations: counts.totalCitByFac.get(f.id) ?? 0,
      serious_citations: counts.seriousCitByFac.get(f.id) ?? 0,
      limitedHistory: (counts.recentInspCountByFac.get(f.id) ?? 0) < 4,
      careChip: memoryCareCardChip(f, stateCode, listCareChip({ stateCode: stateCode, basis, tier })),
      licenseLabel: listLicenseLabel({
        stateCode: stateCode,
        care_category: f.care_category as CareCategory,
        license_type: f.license_type,
        mo_level_of_care: f.mo_level_of_care,
        mn_dementia_care_licensed: f.mn_dementia_care_licensed,
        az_license_level: f.az_license_level,
      }),
      license_type: f.license_type,
      mo_level_of_care: f.mo_level_of_care,
      mn_dementia_care_licensed: f.mn_dementia_care_licensed,
      wa_dementia_care_contract: f.wa_dementia_care_contract,
      wa_earc_sdc_contracted: f.wa_earc_sdc_contracted,
      az_mc_subclass: f.az_mc_subclass,
      az_license_level: f.az_license_level,
      az_memory_care_endorsed: f.az_memory_care_endorsed,
      mc_designation_type: f.mc_designation_type,
      ...contentAliasFields(f.content),
      ...(gateApplies(stateCode)
        ? {
            gateTier: headlineLabel({
              state_code: stateCode,
              name: f.name,
              license_type: f.license_type,
              mce_endorsed: f.mce_endorsed,
              mn_dementia_care_licensed: f.mn_dementia_care_licensed,
              mc_designation_type: f.mc_designation_type,
              secure_beds: f.secure_beds,
              il_dementia_program_flag: f.il_dementia_program_flag,
              mo_alzheimer_scu: f.mo_alzheimer_scu,
              mo_level_of_care: f.mo_level_of_care,
              tx_alzheimer_certified: f.tx_alzheimer_certified,
              wa_memory_care_certified: f.wa_memory_care_certified,
              wa_dementia_care_contract: f.wa_dementia_care_contract,
              wa_earc_sdc_contracted: f.wa_earc_sdc_contracted,
              wa_dementia_specialty: f.wa_dementia_specialty,
              wa_facility_type: f.wa_facility_type,
              ca_cdss_client_served: f.ca_cdss_client_served,
              az_license_level: f.az_license_level,
              az_memory_care_endorsed: f.az_memory_care_endorsed,
            }).tier,
          }
        : {}),
    };
  }
