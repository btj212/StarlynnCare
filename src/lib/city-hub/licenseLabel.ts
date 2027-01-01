import { isNursingHome } from "@/lib/facility/productionAllowList";
import { onlineState, type OnlineState } from "@/lib/states/online";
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
  if (
    upper.includes("RCFE") ||
    upper === "RESIDENTIAL CARE ELDERLY" ||
    (upper.includes("RESIDENTIAL CARE") && upper.includes("ELDERLY"))
  ) {
    return "RCFE";
  }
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
  facility_type?: string | null;
}): string {
  const code = input.stateCode.toUpperCase();
  const online = onlineState(code);
  if (online) return onlineLicenseChip(online, input.facility_type, input.license_type);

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
  if (code === "CA" && lt === "RCF") return "RCFE";
  if (lt) return lt;
  return CATEGORY_SHORT[input.care_category] ?? "Care facility";
}

/** The chip for the type the loader stored. New York and Virginia keep other words in license_type. */
function onlineLicenseChip(
  state: OnlineState,
  facilityType: string | null | undefined,
  licenseType: string | null | undefined,
): string {
  const exact = state.facilityTypes[(facilityType ?? "").trim()];
  if (exact) return exact;
  // Longest first: "Specialty Care Assisted Living Facility" also holds "Assisted Living Facility".
  const named = Object.keys(state.facilityTypes)
    .sort((a, b) => b.length - a.length)
    .find((type) => (licenseType ?? "").includes(type));
  if (named) return state.facilityTypes[named];
  const chips = Object.values(state.facilityTypes);
  return chips.length === 1 ? chips[0] : "Licensed home";
}

/** Uppercase, one space, and no trailing stars. "ALF**" and "RCF*" become "ALF" and "RCF". */
function licenseCode(value: string | null | undefined): string {
  return (value ?? "").trim().toUpperCase().replace(/\s+/g, " ").replace(/\*+$/g, "");
}

/** California stores this license in words. The card says RCFE, which is the chip for a stored "RCFE". */
function caResidentialCareElderly(licenseType: string | null | undefined): boolean {
  return licenseCode(licenseType) === "RESIDENTIAL CARE ELDERLY";
}

/**
 * The state's own name for a known license code. Null when this row is not one of those codes.
 * "Licensed home" is not decided here.
 */
function namedLicense(
  stateCode: string,
  input: {
    license_type?: string | null;
    facility_type?: string | null;
    or_facility_type?: string | null;
    wa_facility_type?: string | null;
    mo_level_of_care?: string | null;
  },
): string | null {
  const license = licenseCode(input.license_type);
  const wa = licenseCode(input.wa_facility_type);
  const orType = licenseCode(input.or_facility_type);
  const mo = licenseCode(input.mo_level_of_care);
  const facility = licenseCode(input.facility_type);

  if (stateCode === "MN") {
    if (license === "ALDC") return "Assisted living with dementia care license";
    if (license === "AL" || license === "ALF") return "Assisted living";
  }
  if (stateCode === "WA") {
    if (wa === "AFH" || license === "AFH" || facility === "AFH") return "Adult family home";
    if (
      license === "BH" ||
      license === "ALF" ||
      license === "BH/ALF" ||
      wa === "ALF" ||
      wa === "BH/ALF"
    ) {
      return "Assisted living";
    }
  }
  if (stateCode === "OR") {
    if (license === "AFH" || orType === "AFH" || facility === "AFH") return "Adult family home";
    if (license === "RCF" || orType === "RCF") return "Residential care facility";
    if (license === "ALF") return "Assisted living";
  }
  if (stateCode === "MO") {
    if (mo === "RCF" || license === "RCF") return "Residential care facility";
    if (mo === "ALF" || license === "ALF") return "Assisted living";
  }
  if (stateCode === "IL" && license === "ALE") return "Assisted living";
  if (stateCode === "AZ") {
    if (license === "ALC") return "Assisted Living Center";
    if (license === "ALH") return "Assisted Living Home";
  }
  if (stateCode === "CA" && (license === "RCFE" || license === "RCFE-CCRC" || license.includes("RCFE"))) {
    return "RCFE";
  }
  if (stateCode === "PA") {
    if (license === "ASSISTED LIVING - SPECIAL CARE") return "Assisted living - special care";
    if (license === "ASSISTED LIVING") return "Assisted living";
  }
  if (stateCode === "TX" && /^TYPE [ABC]$/.test(license)) return "Assisted living";
  if (license === "AL" || license === "ALF") return "Assisted living";
  return null;
}

/** "RCFE" is the one all-caps label the card may show. Anything else in all caps is a raw code. */
function unnamedLicense(label: string): boolean {
  if (label === "RCFE") return false;
  if (label === "Care facility") return true;
  if (/memory care/i.test(label)) return true;
  return label === label.toUpperCase() && /[A-Z]/.test(label);
}

/**
 * Sibling-card type. Uses listLicenseLabel, the facility page's license chip,
 * then the state's own name for a code the chip still prints as a code.
 * A nursing home uses the "Nursing home" badge. Colorado keeps "Assisted living".
 * "Licensed home" is an empty type, or a code that still has no name.
 * The card does not say "memory care", and "RCFE" is the only all-caps label.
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
  const online = onlineState(stateCode);
  if (online) return onlineLicenseChip(online, input.facility_type, input.license_type);
  if (stateCode === "CO") return "Assisted living";
  if (stateCode === "CA" && caResidentialCareElderly(input.license_type)) return "RCFE";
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
  if (!unnamedLicense(chip)) return chip;
  return namedLicense(stateCode, input) ?? "Licensed home";
}

export function listSectionDeck(stateSlug: string, size: "large" | "medium"): string {
  const slug = stateSlug.toLowerCase();
  if (onlineState(slug)) return size === "large" ? "Licensed homes with 50 or more beds." : "Licensed homes with 7 to 49 beds.";
  if (size === "large") {
    if (slug === "washington") return "Larger assisted living communities in this city.";
    if (slug === "oregon") return "Larger Oregon licensed homes.";
    if (slug === "minnesota") return "Larger assisted living communities, including ALDC licenses.";
    if (slug === "missouri") return "Larger DHSS-licensed assisted living and residential care homes.";
    return "Community-style facilities (purpose-built buildings, common in regional chains).";
  }
  if (slug === "colorado") return "Smaller assisted living residences.";
  if (slug === "arizona") return "Small to medium Directed Care homes authorized for memory care services.";
  if (slug === "washington") return "Small to medium assisted living and adult family homes.";
  if (slug === "oregon") {
    return "Small to medium residential care, assisted living, and adult foster homes.";
  }
  if (slug === "minnesota") {
    return "Small to medium Minnesota assisted living homes. ALDC is the dementia-care license; AL is not.";
  }
  if (slug === "missouri") {
    return "Small to medium DHSS-licensed assisted living (ALF) and residential care (RCF) homes.";
  }
  if (slug === "california") {
    return "Small to medium licensed RCFEs.";
  }
  return "Small to medium licensed homes listed for this city.";
}

export function listSectionTitle(stateSlug: string, size: "large" | "medium"): string {
  const beds = size === "large" ? "50+ beds" : "7–49 beds";
  const slug = stateSlug.toLowerCase();
  // These headings only wrap the memory-care group. California and Oregon
  // can name that group; other states keep the license-neutral title.
  if (slug === "california") return `Memory care · ${beds}`;
  if (slug === "oregon") return `Memory care endorsed · ${beds}`;
  return `Licensed homes · ${beds}`;
}
