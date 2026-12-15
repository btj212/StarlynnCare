import { listedInMemoryCareGroup } from "@/lib/city-hub/careSetting";

/**
 * Memory care list pages: /{state}/memory-care and /{state}/{place}/memory-care.
 *
 * The site lists every licensed elder-care home. These pages list only the
 * homes whose state record carries the memory care label, so a family who
 * searches for memory care lands on a page that is only memory care.
 *
 * Launch states are the ones where the hub already says "including N with
 * memory care" and the label is sound. Oregon joined on 2026-12-15, after its
 * endorsement label was corrected from the state roster and put on a weekly
 * sync (scrapers/or_mce_sync.py).
 * Colorado is out: CDPHE publishes no memory care roster, so no Colorado home
 * has a regulator record for the label. Illinois joined when its name-only
 * labels were dropped and its hub stopped being all memory care. AZ, WA, PA
 * and TX keep the memory care clause off their hubs (MEMORY.md), so they get
 * no list page either. One rule decides the label: MEMORY.md 2026-12-15.
 */
export const MEMORY_CARE_LIST_STATES: ReadonlySet<string> = new Set(["CA", "MN", "MO", "UT", "OR", "IL"]);

/** A place page exists only with at least this many labeled homes. Below it the route 404s. */
export const MEMORY_CARE_LIST_MIN_HOMES = 3;

export function memoryCareListEnabled(stateCode: string): boolean {
  return MEMORY_CARE_LIST_STATES.has(stateCode.toUpperCase());
}

export function memoryCareListPageExists(stateCode: string, memoryCareHomes: number): boolean {
  return memoryCareListEnabled(stateCode) && memoryCareHomes >= MEMORY_CARE_LIST_MIN_HOMES;
}

export function memoryCareListPath(stateSlug: string, placeSlug?: string): string {
  return placeSlug ? `/${stateSlug}/${placeSlug}/memory-care` : `/${stateSlug}/memory-care`;
}

/**
 * A home belongs on a memory care list only when it is in the hub's memory
 * care group AND its record says it serves memory care. Families read the
 * page title as a promise about every home on it, so an unlabeled home must
 * never appear, even if another signal would put it in the hub's group.
 */
export function isMemoryCareListHome(
  stateSlug: string,
  row: {
    serves_memory_care: boolean | null | undefined;
    memory_care_disclosure_filed: boolean | null | undefined;
    tx_alzheimer_certified?: boolean | null;
    az_license_level?: string | null;
  },
): boolean {
  if (row.serves_memory_care !== true) return false;
  return listedInMemoryCareGroup({
    stateSlug,
    servesMemoryCare: true,
    memoryCareDisclosureFiled: row.memory_care_disclosure_filed === true,
    txAlzheimerCertified: row.tx_alzheimer_certified,
    azLicenseLevel: row.az_license_level,
  });
}
