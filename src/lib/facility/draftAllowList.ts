/**
 * PLACEHOLDER from Data Pipeline dry run v2 elder-care bucket, pending Blake.
 * Nursing homes excluded.
 *
 * Draft rendering and draft cohort counts only. The production gate
 * allow-list in scrapers/recompute_publishable.py stays empty until Blake
 * approves it. An empty production list does not filter. This stand-in does.
 */

export type DraftAllowHome = {
  stateCode: string;
  name?: string | null;
  licenseType?: string | null;
  facilityType?: string | null;
  orFacilityType?: string | null;
  waFacilityType?: string | null;
};

const NAME_EXCLUDE: RegExp[] = [
  /\bchild\b/i,
  /\badolescent\b/i,
  /\bbehavioral\b/i,
  /\bpsychiatric\b/i,
  /\bmental health\b/i,
  /\bicf\b/i,
  /\biid\b/i,
  /\bintellectual\b/i,
  /\bdevelopmental\b/i,
  /\bgroup home\b/i,
  /\bhospital\b/i,
  /\btreatment center\b/i,
  /\bcrisis\b/i,
  /\bsubstance\b/i,
  /\bdetox\b/i,
];

/** Rule 1. "Fountain of Youth" is not the youth exclusion. */
export function draftNameExcluded(name: string | null | undefined): boolean {
  const text = name ?? "";
  const youth = /\byouth\b/i.test(text) && !/fountain of youth/i.test(text);
  return youth || NAME_EXCLUDE.some((pattern) => pattern.test(text));
}

function license(home: DraftAllowHome): string {
  return (home.licenseType ?? "").trim().toUpperCase();
}

/** Rule 2. Nursing homes are off the stand-in. */
export function draftNursingHome(home: DraftAllowHome): boolean {
  const kind = (home.facilityType ?? "").trim().toLowerCase();
  if (kind === "nursing home") return true;
  const type = license(home);
  const state = home.stateCode.toUpperCase();
  if (state === "OR" && type === "NF") return true;
  if (state === "UT" && type === "NURSING CARE FACILITY") return true;
  return false;
}

/** Rules 3 and 4. These homes are off the stand-in. */
export function draftCantTell(home: DraftAllowHome): boolean {
  const state = home.stateCode.toUpperCase();
  const type = license(home);
  if (state === "OR" && (type === "AFH" || type === "RCF") && !(home.orFacilityType ?? "").trim()) {
    return true;
  }
  if (state === "CO" && type === "ALR/BISL") return true;
  const homeCare = /home health|home care/i.test(home.name ?? "");
  if (!homeCare) return false;
  const caResidence = state === "CA" && (type === "RESIDENTIAL CARE ELDERLY" || type.startsWith("RCFE"));
  return !caResidence;
}

/** Rule 5. License types the stand-in counts as elder-care residential. */
export function draftElderLicense(home: DraftAllowHome): boolean {
  const state = home.stateCode.toUpperCase();
  const type = license(home);
  const wa = (home.waFacilityType ?? "").trim().toUpperCase();
  switch (state) {
    case "CA":
      return type === "RESIDENTIAL CARE ELDERLY" || type.startsWith("RCFE");
    case "CO":
      return type === "ALR ONLY" || type === "ALR/ACF";
    case "MN":
      return type === "AL" || type === "ALDC";
    case "MO":
      return type === "ALF" || type === "RCF" || type.startsWith("RCF");
    case "OR":
      return type === "ALF";
    case "PA":
      return type.startsWith("ASSISTED LIVING");
    case "WA":
      return type === "BH" || type === "ALF" || type === "BH/ALF" || wa === "ALF" || wa === "BH";
    case "AZ":
      return (
        type === "ALC" ||
        type === "ALH" ||
        type === "ASSISTED LIVING CENTER" ||
        type === "ASSISTED LIVING HOME"
      );
    default:
      return false;
  }
}

/**
 * True when a home that is not already published would enter a draft cohort.
 * Rules run in the audit's order. Nursing homes and can't-tell are off.
 */
export function passesDraftStandIn(home: DraftAllowHome): boolean {
  if (draftNameExcluded(home.name)) return false;
  if (draftNursingHome(home)) return false;
  if (draftCantTell(home)) return false;
  return draftElderLicense(home);
}
