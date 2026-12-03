import { isNursingHome } from "@/lib/facility/productionAllowList";
import type { CareCategory } from "@/lib/types";

const CATEGORY_SHORT: Partial<Record<CareCategory, string>> = {
  rcfe_memory_care: "RCFE",
  rcfe_general: "RCFE",
  alf_memory_care: "ALF",
  alf_general: "ALF",
  snf_general: "Nursing home",
  snf_dementia_scu: "Nursing home",
  ccrc: "CCRC",
};

function compactLicense(raw: string): string {
  const t = raw.trim();
  if (!t) return "";
  const upper = t.toUpperCase();
  if (upper === "RCF" || upper.includes("RESIDENTIAL CARE")) return "RCF";
  if (upper === "ALF" || upper === "ALF**" || upper.startsWith("ALF")) {
    return upper.includes("**") ? "ALF**" : "ALF";
  }
  if (upper === "NF" || upper === "SNF" || upper.includes("NURSING")) return "NF";
  if (upper === "ALDC" || upper.includes("DEMENTIA CARE")) return "ALDC";
  if (upper === "AL" || upper === "ASSISTED LIVING") return "AL";
  if (upper.includes("RCFE") && upper.includes("CCRC")) return "RCFE-CCRC";
  if (upper.includes("RCFE")) return "RCFE";
  if (upper.includes("PERSONAL CARE")) return "Personal care";
  return t;
}

/**
 * Card / list license chip. Prefer the state's own license field over the
 * California-shaped care_category (which labeled Oregon RCFs as ALF and
 * every Missouri home as "Care facility").
 */
export function listLicenseLabel(input: {
  stateCode: string;
  care_category: CareCategory;
  license_type?: string | null;
  mo_level_of_care?: string | null;
  mn_dementia_care_licensed?: boolean | null;
  /** ADHS care level. Personal and Supervisory replace the Directed Care chip. */
  az_license_level?: string | null;
}): string {
  const code = input.stateCode.toUpperCase();

  if (code === "AZ") {
    const level = input.az_license_level?.trim() ?? "";
    const home = /home/i.test(input.license_type ?? "");
    if (level === "Personal Care") return home ? "Personal Care Home" : "Personal Care";
    if (level === "Supervisory Care") return home ? "Supervisory Care Home" : "Supervisory Care";
  }

  if (code === "MO") {
    const level = compactLicense(input.mo_level_of_care ?? "");
    if (level) return level;
    const lt = compactLicense(input.license_type ?? "");
    return lt || "ALF/RCF";
  }

  if (code === "MN") {
    if (input.mn_dementia_care_licensed === false) {
      return "Assisted living (no dementia care license)";
    }
    const lt = compactLicense(input.license_type ?? "");
    if (lt) return lt;
    return input.mn_dementia_care_licensed ? "ALDC" : "Assisted living";
  }

  if (code === "OR") {
    const lt = compactLicense(input.license_type ?? "");
    if (lt) return lt;
  }

  if (code === "CO" && input.care_category.startsWith("alf")) {
    return "Assisted living";
  }

  const lt = compactLicense(input.license_type ?? "");
  if (lt) return lt;
  return CATEGORY_SHORT[input.care_category] ?? "Care facility";
}

/** California stores this license in words. The card says RCFE, which is the chip for a stored "RCFE". */
function caResidentialCareElderly(licenseType: string | null | undefined): boolean {
  const normalized = (licenseType ?? "").trim().toUpperCase().replace(/\s+/g, " ");
  return normalized === "RESIDENTIAL CARE ELDERLY";
}

/**
 * An abbreviation the chip did not turn into words: "BH", "TYPE B", "ALF", "ALE".
 * A license written out in words ("Assisted Living Home", "ASSISTED LIVING - SPECIAL CARE")
 * is not one of these. "RCFE" is the California name the card is allowed to show.
 */
function rawLicenseCode(label: string): boolean {
  if (label === "RCFE") return false;
  if (/[a-z]/.test(label)) return false;
  const words = label.split(/[^A-Za-z]+/).filter(Boolean);
  return words.length > 0 && words.every((word) => word.length <= 4);
}

/**
 * Sibling-card type. Uses listLicenseLabel, the facility page's license chip.
 * A nursing home uses the "Nursing home" badge that chip sits next to, so the
 * card never says RCFE, assisted living, or memory care. Colorado keeps the
 * card's existing "Assisted living" text. An empty type is "Licensed home",
 * not the care-category fallback that printed RCFE outside California.
 * A raw code the chip does not spell out is also "Licensed home".
 */
export function siblingCardLicenseLabel(input: {
  stateCode: string;
  care_category?: string | null;
  license_type?: string | null;
  facility_type?: string | null;
  or_facility_type?: string | null;
  wa_facility_type?: string | null;
  mo_level_of_care?: string | null;
  mn_dementia_care_licensed?: boolean | null;
  az_license_level?: string | null;
}): string {
  const stateCode = input.stateCode.toUpperCase();
  if (
    isNursingHome({
      stateCode,
      licenseType: input.license_type,
      facilityType: input.facility_type,
      orFacilityType: input.or_facility_type,
      waFacilityType: input.wa_facility_type,
      moLevelOfCare: input.mo_level_of_care,
    })
  ) {
    return "Nursing home";
  }
  if (stateCode === "CO") return "Assisted living";
  if (stateCode === "CA" && caResidentialCareElderly(input.license_type)) return "RCFE";
  if (stateCode === "WA" && (input.wa_facility_type ?? "").trim().toUpperCase() === "AFH") {
    return "Adult family home";
  }
  const stored =
    Boolean(input.license_type?.trim()) ||
    Boolean(input.facility_type?.trim()) ||
    Boolean(input.or_facility_type?.trim()) ||
    Boolean(input.wa_facility_type?.trim()) ||
    Boolean(input.mo_level_of_care?.trim()) ||
    Boolean(input.az_license_level?.trim()) ||
    input.mn_dementia_care_licensed != null;
  if (!stored) return "Licensed home";
  const chip = listLicenseLabel({
    stateCode,
    care_category: (input.care_category || "alf_general") as CareCategory,
    license_type: input.license_type,
    mo_level_of_care: input.mo_level_of_care,
    mn_dementia_care_licensed: input.mn_dementia_care_licensed,
    az_license_level: input.az_license_level,
  });
  if (chip === "Care facility" || rawLicenseCode(chip)) return "Licensed home";
  return chip;
}

export function listSectionDeck(stateSlug: string, size: "large" | "medium"): string {
  const slug = stateSlug.toLowerCase();
  if (size === "large") {
    if (slug === "washington") return "Larger assisted living communities in this city.";
    if (slug === "oregon") return "Larger Oregon homes with a Memory Care Endorsement.";
    if (slug === "minnesota") return "Larger assisted living communities, including ALDC licenses.";
    if (slug === "missouri") return "Larger DHSS-licensed assisted living and residential care homes.";
    return "Community-style facilities (purpose-built buildings, common in regional chains).";
  }
  if (slug === "colorado") return "Smaller assisted living residences with a memory-care program.";
  if (slug === "arizona") return "Small to medium Directed Care homes authorized for memory care services.";
  if (slug === "washington") return "Small to medium assisted living and adult family homes.";
  if (slug === "oregon") {
    return "Small to medium residential care and assisted living homes with a Memory Care Endorsement.";
  }
  if (slug === "minnesota") {
    return "Small to medium Minnesota assisted living homes. ALDC is the dementia-care license; AL is not.";
  }
  if (slug === "missouri") {
    return "Small to medium DHSS-licensed assisted living (ALF) and residential care (RCF) homes.";
  }
  if (slug === "california") {
    return "Small to medium freestanding RCFEs with a memory-care program.";
  }
  return "Small to medium licensed homes listed for this city.";
}

export function listSectionTitle(stateSlug: string, size: "large" | "medium"): string {
  const slug = stateSlug.toLowerCase();
  const beds = size === "large" ? "50+ beds" : "7–49 beds";
  if (slug === "washington") return `Listed homes · ${beds}`;
  if (slug === "oregon") return `Memory care endorsed · ${beds}`;
  if (slug === "minnesota") return `Assisted living · ${beds}`;
  if (slug === "missouri") return `Assisted living and residential care · ${beds}`;
  if (slug === "arizona") return `Directed Care · ${beds}`;
  return `Memory care · ${beds}`;
}
