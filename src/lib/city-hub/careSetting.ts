/**
 * State-accurate care-setting copy.
 *
 * A city hub lists every publishable home. Directed Care, a Washington
 * dementia credential, a Pennsylvania personal-care or assisted-living
 * license, and Texas Alzheimer certification are labels on that list.
 * A.A.C. R9-10-816 attaches memory-care service requirements to an
 * assisted living facility authorized for directed care (HB2764 / Laws
 * 2024, Ch. 100 did not create a separate Memory Care subclass). A
 * Washington home is memory care only with Memory Care Certified status,
 * a Specialized Dementia Care contract, or the operator's own page for
 * that address. An adult family home can qualify only from that operator page.
 * The DSHS dementia specialty is staff training. On an adult family home it
 * is a staff-training credential, not memory care and not a confirmation
 * that the home accepts residents with dementia. A separate label,
 * "Confirmed: accepts residents with dementia", is only for a home that
 * told StarlynnCare it accepts residents and has no secured unit.
 */

import { azDirectedCareLicense } from "@/lib/facility/azDirectedCare";
import {
  CA_ACCEPTS_DEMENTIA_CHIP,
  CA_DEMENTIA_CLIENT_LABEL,
  CONFIRMED_ACCEPTS_CHIP,
  DEMENTIA_CREDENTIAL_CHIP,
  type DementiaAcceptanceTier,
  type MemoryCareBasis,
} from "@/lib/facility/memoryCareBasis";
import { GATE_ENFORCED } from "@/lib/quality/gate";
import { onlineState } from "@/lib/states/online";

export type CareSettingCopy = {
  /** Short noun for the whole listed set: "licensed homes". */
  hubNoun: string;
  /**
   * Noun for a memory-care subset. Nearby facility copy uses this when hubNoun
   * names every listed home, so that sentence keeps its old meaning.
   */
  memoryCareNoun?: string;
  /** Singular noun for any home on the full listed set. */
  facilityNoun: string;
  /** H1 topic: "Licensed homes in Mesa, AZ" */
  h1Topic: string;
  /** JSON-LD / breadcrumb collection name. */
  collectionName: (cityName: string) => string;
  /** One-line license explainer for the answer box. */
  licenseExplainer: string;
  /** Name of the overall peer cohort: every licensed home in the size band. */
  peerSet: string;
};

export function careSettingCopy(stateCode: string): CareSettingCopy {
  const code = stateCode.toUpperCase();

  const online = onlineState(code);
  if (online) {
    return {
      hubNoun: "licensed homes",
      facilityNoun: "licensed home",
      h1Topic: "Licensed homes",
      collectionName: (city) => `Licensed homes in ${city}`,
      licenseExplainer: online.licenseExplainer,
      peerSet: `${online.name} licensed homes`,
    };
  }

  if (code === "AZ") {
    return {
      hubNoun: "licensed homes",
      memoryCareNoun: "Directed Care homes",
      facilityNoun: "licensed home",
      h1Topic: "Licensed homes",
      collectionName: (city) => `Licensed homes in ${city}`,
      licenseExplainer:
        "Directed Care is an Arizona assisted-living license level under A.A.C. R9-10-816. It authorizes memory care services. It is not a separate Memory Care subclass, and it is not the only license on this list.",
      peerSet: "Arizona licensed homes",
    };
  }

  if (code === "WA") {
    return {
      hubNoun: "licensed homes",
      memoryCareNoun: "homes that serve people with dementia",
      facilityNoun: "licensed home",
      h1Topic: "Licensed homes",
      collectionName: (city) => `Licensed homes in ${city}`,
      licenseExplainer:
        "Washington DSHS inspects assisted living facilities and adult family homes. A Specialized Dementia Care contract is a separate Medicaid dementia-care signal, not the default license.",
      peerSet: "Washington licensed homes",
    };
  }

  if (code === "PA") {
    return {
      hubNoun: "licensed homes",
      memoryCareNoun: "personal care and assisted living homes",
      facilityNoun: "licensed home",
      h1Topic: "Licensed homes",
      collectionName: (city) => `Licensed homes in ${city}`,
      licenseExplainer:
        "In Pennsylvania most dementia care is provided in Personal Care Homes (55 Pa Code Ch 2600) or Assisted Living Residences (Ch 2800), inspected by DHS OLTL.",
      peerSet: "Pennsylvania personal care and assisted living",
    };
  }

  if (code === "TX") {
    return {
      hubNoun: "licensed homes",
      memoryCareNoun: "Alzheimer-certified assisted living facilities",
      facilityNoun: "licensed home",
      h1Topic: "Licensed homes",
      collectionName: (city) => `Licensed homes in ${city}`,
      licenseExplainer:
        "Texas Alzheimer certification is an HHSC credential for a Type B assisted living home. A listed home can hold an assisted living license without that certification.",
      peerSet: "Texas licensed homes",
    };
  }

  if (code === "CO") {
    return {
      hubNoun: "licensed homes",
      memoryCareNoun: "memory care facilities",
      facilityNoun: "licensed home",
      h1Topic: "Licensed homes",
      collectionName: (city) => `Licensed homes in ${city}`,
      licenseExplainer:
        "Colorado does not issue a separate memory-care license. Assisted living citations are CDPHE Level A–E; nursing homes use CMS F-tags.",
      peerSet: "Colorado licensed homes",
    };
  }

  if (code === "OR") {
    return {
      hubNoun: "licensed homes",
      memoryCareNoun: "memory care endorsed homes",
      facilityNoun: "licensed home",
      h1Topic: "Licensed homes",
      collectionName: (city) => `Licensed homes in ${city}`,
      licenseExplainer:
        "This page lists every publishable licensed home. A DHS Memory Care Endorsement under ORS 443.886 is shown on a home's record when that home holds one.",
      peerSet: "Oregon licensed homes",
    };
  }

  if (code === "MN") {
    return {
      hubNoun: "assisted living homes",
      facilityNoun: "licensed home",
      h1Topic: "Licensed homes",
      collectionName: (city) => `Licensed homes in ${city}`,
      licenseExplainer:
        "Minnesota memory care requires an Assisted Living with Dementia Care (ALDC) license under Minn. Stat. ch. 144G. Homes licensed only as assisted living (AL) are listed and labeled separately.",
      peerSet: "Minnesota assisted living",
    };
  }

  if (code === "MO") {
    return {
      hubNoun: "licensed homes",
      memoryCareNoun: "DHSS-licensed assisted living and residential care homes",
      facilityNoun: "licensed home",
      h1Topic: "Licensed homes",
      collectionName: (city) => `Licensed homes in ${city}`,
      licenseExplainer:
        "Missouri homes here are licensed as assisted living or residential care facilities by DHSS under 19 CSR 30. There is no separate memory-care license.",
      peerSet: "Missouri licensed homes",
    };
  }

  if (code === "CA") {
    return {
      hubNoun: "licensed homes",
      memoryCareNoun: "licensed memory care facilities",
      facilityNoun: "licensed home",
      h1Topic: "Licensed homes",
      collectionName: (city) => `Licensed homes in ${city}`,
      licenseExplainer:
        "A listed California home holds an RCFE, RCFE-CCRC, or Residential Care Elderly license, or it is a nursing home. Memory care is a label on that home's own record.",
      peerSet: "California licensed homes",
    };
  }

  return {
    hubNoun: "licensed homes",
    memoryCareNoun: "licensed memory care facilities",
    facilityNoun: "licensed home",
    h1Topic: "Licensed homes",
    collectionName: (city) => `Licensed homes in ${city}`,
    licenseExplainer:
      "This page lists every publishable licensed home. A dementia-care label is shown on a home's record when the state file has one for that home.",
    peerSet: "licensed homes",
  };
}

/** Overall peer cohort. The memory-care layer has its own sentence in peerCohort.ts. */
export function peerSetPhrase(stateCode: string, stateName: string): string {
  const setting = careSettingCopy(stateCode);
  return setting.peerSet === "licensed homes" ? `${stateName} licensed homes` : setting.peerSet;
}

/** True when a list/profile may print a "Memory care" chip. */
export function showsMemoryCareLabel(basis: MemoryCareBasis): boolean {
  return basis.kind === "memory-care";
}

/**
 * When the caller has given the card a chip (`string` or `null`, not
 * `undefined`), that chip decides the memory-care group for every state.
 * Arizona stays Directed Care only. Washington `CONFIRMED_ACCEPTS_CHIP` and
 * `DEMENTIA_CREDENTIAL_CHIP` stay out. Callers that omit `careChip` keep the
 * row-flag rule (`serves_memory_care` / disclosure / Texas Alzheimer).
 */
export function listedInMemoryCareGroup(input: {
  stateSlug: string;
  careChip?: string | null;
  servesMemoryCare: boolean;
  memoryCareDisclosureFiled: boolean;
  txAlzheimerCertified?: boolean | null;
  /** Set only when the quality gate is enforced. Tier A is the memory-care section. */
  gateTier?: "A" | "B" | "none";
  /** Arizona license level. Used when the card has not been given a chip. */
  azLicenseLevel?: string | null;
}): boolean {
  if (GATE_ENFORCED && input.gateTier) {
    return input.gateTier === "A";
  }
  if (input.careChip !== undefined) {
    if (
      input.careChip === CONFIRMED_ACCEPTS_CHIP ||
      input.careChip === DEMENTIA_CREDENTIAL_CHIP ||
      input.careChip === CA_ACCEPTS_DEMENTIA_CHIP
    ) {
      return false;
    }
    if (input.stateSlug === "arizona") return input.careChip === "Directed Care";
    return Boolean(input.careChip);
  }
  if (input.stateSlug === "arizona" && input.azLicenseLevel !== undefined) {
    return azDirectedCareLicense(input.azLicenseLevel);
  }
  return (
    input.memoryCareDisclosureFiled ||
    input.servesMemoryCare ||
    Boolean(input.txAlzheimerCertified)
  );
}

export function listCareChip(input: {
  stateCode: string;
  basis: MemoryCareBasis;
  tier?: DementiaAcceptanceTier;
}): string | null {
  if (input.tier === "confirmed-accepts") return CONFIRMED_ACCEPTS_CHIP;
  if (input.tier === "credential") return DEMENTIA_CREDENTIAL_CHIP;
  const code = input.stateCode.toUpperCase();
  if (input.basis.kind === "memory-care") {
    const online = onlineState(code);
    if (online) return online.memoryCare?.chip ?? null;
    if (code === "WA") {
      const label = input.basis.label;
      if (/memory-care certified/i.test(label)) return "Memory Care Certified";
      if (/operator's own page/i.test(label)) return "Memory care program (operator)";
      if (/dementia care contract/i.test(label)) return "Specialized Dementia Care contract";
      return null;
    }
    if (code === "PA") return "Special care";
    if (code === "AZ") return "Directed Care";
    return "Memory care";
  }
  if (code === "WA" && /no secured or dedicated memory-care unit/i.test(input.basis.label)) {
    return CONFIRMED_ACCEPTS_CHIP;
  }
  if (code === "WA" && /not a secured memory-care unit/i.test(input.basis.label)) {
    return DEMENTIA_CREDENTIAL_CHIP;
  }
  // California client type 983: accepts residents with dementia, a care
  // level, never memory care (MEMORY.md 2026-12-15).
  if (code === "CA" && input.basis.kind === "care-level" && input.basis.label === CA_DEMENTIA_CLIENT_LABEL) {
    return CA_ACCEPTS_DEMENTIA_CHIP;
  }
  return null;
}

export type CityHubCardGroup =
  | "memory-care"
  | "confirmed-accepts"
  | "credential"
  | "other"
  | "small";

export const SMALL_HOMES_SECTION_TITLE = "Small homes";

export const SMALL_HOMES_SECTION_DECK =
  "Licensed homes with 6 or fewer residents.";

/** First paint of the Small homes section. The rest open with “Show all N”. */
export const SMALL_HOMES_PREVIEW_COUNT = 24;

/**
 * Card sections, top to bottom. Memory care, then the two Washington tier
 * sections, then Small homes, then other licensed facilities. A home is in
 * exactly one of these.
 */
export const CITY_HUB_SECTION_ORDER = [
  "memory-care-large",
  "memory-care-medium",
  "confirmed-accepts",
  "credential",
  "small",
  "other",
] as const;

export type CityHubSectionId = (typeof CITY_HUB_SECTION_ORDER)[number];

/**
 * Which first-grid section a card belongs in. A Washington tier-2 home
 * stays in that section even at 6 beds or fewer, so it is not also listed
 * under Small homes. Every other home of 6 beds or fewer is Small homes.
 */
export function cityHubCardGroup(input: {
  careChip?: string | null;
  capacityTier: "small" | "medium" | "large" | "unknown";
  inMemoryCareGroup: boolean;
}): CityHubCardGroup {
  if (input.careChip === CONFIRMED_ACCEPTS_CHIP) return "confirmed-accepts";
  if (input.careChip === DEMENTIA_CREDENTIAL_CHIP) return "credential";
  if (input.capacityTier === "small") return "small";
  if (input.inMemoryCareGroup) return "memory-care";
  return "other";
}

/** One section id per home. Large and medium memory care are separate headings. */
export function cityHubSectionId(input: {
  careChip?: string | null;
  capacityTier: "small" | "medium" | "large" | "unknown";
  inMemoryCareGroup: boolean;
}): CityHubSectionId {
  const group = cityHubCardGroup(input);
  if (group === "memory-care") {
    return input.capacityTier === "large" ? "memory-care-large" : "memory-care-medium";
  }
  return group;
}
