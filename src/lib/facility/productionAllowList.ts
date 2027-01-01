/**
 * Production listing rules Blake approved on Dec 3 2026.
 * Elder-care residential and nursing homes are in. Name exclusions run first.
 * The 145 Minnesota ids are the only exception, from mn_moved_to_elder.csv.
 */

import { MN_ELDER_EXCEPTION_IDS } from "@/lib/facility/mnElderExceptionIds";
import { onlineState } from "@/lib/states/online";

export type ListingHome = {
  id?: string | null;
  stateCode: string;
  name?: string | null;
  licenseType?: string | null;
  facilityType?: string | null;
  orFacilityType?: string | null;
  waFacilityType?: string | null;
  moLevelOfCare?: string | null;
};

export type ListingBucket = "elder" | "nursing" | "out";

/** Approved license-type names. Nursing also matches facility_type, below. */
export const LICENSE_TYPE_ALLOWLIST: Record<string, readonly string[]> = {
  AZ: ["ALC", "ALH", "Assisted Living Center", "Assisted Living Home"],
  CA: ["RCFE", "RCFE-CCRC", "RESIDENTIAL CARE ELDERLY"],
  CO: ["ALR ONLY", "ALR/ACF"],
  IL: ["ALE"],
  MN: ["AL", "ALDC"],
  MO: ["RCF", "RCF*", "ALF", "ALF**"],
  OR: ["ALF", "AFH", "RCF", "NF"],
  PA: ["ASSISTED LIVING", "PERSONAL CARE HOMES"],
  TX: ["TYPE A", "TYPE B", "TYPE C"],
  UT: [
    "Nursing Care Facility",
    "Assisted Living Facility - Type I",
    "Assisted Living Facility - Type II",
  ],
  WA: ["BH", "ALF", "BH/ALF", "AFH"],
};

const NAME_EXCLUDE =
  /\b(child|adolescen|juvenile|behavio|psychiatr|mental health|intellectual|developmental|group home|hospital|treatment center|crisis|substance|detox)|\b(youth|icf|iid)\b/i;

const HOME_CARE = /home health|home care|homecare/i;

function license(home: ListingHome): string {
  return (home.licenseType ?? "").trim();
}

function upper(value: string | null | undefined): string {
  return (value ?? "").trim().toUpperCase();
}

/** DP v2.3 name rule. "Fountain of Youth" is not the youth exclusion. */
export function nameExcluded(name: string | null | undefined): boolean {
  const text = name ?? "";
  if (/fountain of youth/i.test(text)) {
    return NAME_EXCLUDE.test(text.replace(/fountain of youth/gi, " "));
  }
  return NAME_EXCLUDE.test(text);
}

function homeCareOut(home: ListingHome): boolean {
  if (home.stateCode.toUpperCase() === "CA") return false;
  if (!HOME_CARE.test(home.name ?? "")) return false;
  // By license type, not by id. An Assisted Living Center stays out.
  const state = home.stateCode.toUpperCase();
  // Texas lists assisted living licenses only, so "home care" is just a name there.
  if (state === "TX") return false;
  // The same is true of every state loaded from its own assisted living list.
  if (onlineState(state)) return false;
  if (state === "AZ" && license(home) === "Assisted Living Home") return false;
  if (state === "WA" && upper(home.waFacilityType) === "AFH") return false;
  return true;
}

/** facility_type Nursing Home, OR NF, UT Nursing Care Facility, and the same rows in PA, CO, and WA. */
export function isNursingHome(home: ListingHome): boolean {
  if ((home.facilityType ?? "").trim() === "Nursing Home") return true;
  const type = license(home);
  return type === "NF" || type === "Nursing Care Facility";
}

function orTypeKnown(home: ListingHome): boolean {
  const kind = upper(home.orFacilityType);
  return kind === "AFH" || kind === "RCF";
}

function elderLicense(home: ListingHome): boolean {
  const state = home.stateCode.toUpperCase();
  const type = license(home);
  const typeUp = type.toUpperCase();
  const online = onlineState(state);
  if (online) return (home.facilityType ?? "").trim() in online.facilityTypes;
  switch (state) {
    case "CA":
      return typeUp === "RESIDENTIAL CARE ELDERLY" || typeUp.startsWith("RCFE");
    case "CO":
      return type === "ALR ONLY" || type === "ALR/ACF";
    case "MN":
      return type === "AL" || type === "ALDC";
    case "IL":
      return type === "ALE";
    case "MO": {
      const level = (home.moLevelOfCare ?? "").trim();
      const mo = ["RCF", "RCF*", "ALF", "ALF**"];
      return mo.includes(level) || mo.includes(type);
    }
    case "OR":
      if (type === "ALF") return true;
      return (type === "AFH" || type === "RCF") && orTypeKnown(home);
    case "PA":
      return typeUp.startsWith("ASSISTED LIVING") || type === "PERSONAL CARE HOMES";
    case "TX":
      return type === "TYPE A" || type === "TYPE B" || type === "TYPE C";
    case "UT":
      return type === "Assisted Living Facility - Type I" || type === "Assisted Living Facility - Type II";
    case "WA": {
      const wa = upper(home.waFacilityType);
      return type === "BH" || type === "ALF" || type === "BH/ALF" || wa === "ALF" || wa === "BH" || wa === "AFH";
    }
    case "AZ":
      return (
        typeUp === "ALC" ||
        typeUp === "ALH" ||
        type === "Assisted Living Center" ||
        type === "Assisted Living Home"
      );
    default:
      return false;
  }
}

/**
 * Bucket order from the dry-run SQL: Minnesota exception, name, home-care
 * name, nursing, Oregon unknown type, then elder-care license.
 */
export function listingBucket(home: ListingHome): ListingBucket {
  if (home.id && MN_ELDER_EXCEPTION_IDS.has(home.id)) return "elder";
  if (nameExcluded(home.name)) return "out";
  if (homeCareOut(home)) return "out";
  if (isNursingHome(home)) return "nursing";
  if (home.stateCode.toUpperCase() === "OR") {
    const type = license(home);
    if ((type === "AFH" || type === "RCF") && !orTypeKnown(home)) return "out";
  }
  if (home.stateCode.toUpperCase() === "CO" && license(home) === "ALR/BISL") return "out";
  if (elderLicense(home)) return "elder";
  return "out";
}

export function listingAllowed(home: ListingHome): boolean {
  return listingBucket(home) !== "out";
}
