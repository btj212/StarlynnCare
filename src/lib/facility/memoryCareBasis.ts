import type { CaMemoryCareDesignationBasis, CareCategory } from "@/lib/types";
import { regulatorFor } from "@/lib/states/regulators";
import { onlineState } from "@/lib/states/online";
import { AZ_MC_LEVEL1_LABEL } from "@/lib/facility/azMcProgram";
import { azDirectedCareLicense } from "@/lib/facility/azDirectedCare";
import { listLicenseLabel } from "@/lib/city-hub/licenseLabel";

/**
 * Why a published home is listed as memory care, using only a state file
 * we already store. A name match, a chain note, or a manual review is not
 * a state file. Oregon's `mce_evidence` is quoted only when it is a
 * sentence. Ingest tokens such as `providers_csv` are not printed.
 */
export type MemoryCareBasisKind = "none" | "care-level" | "memory-care";

export type MemoryCareBasis = {
  recorded: boolean;
  /**
   * `memory-care` is a recorded dementia-care designation (OR endorsement,
   * WA Memory Care Certified or Specialized Dementia Care contract, an
   * operator page for that address, CA dementia-care plan, AZ Directed
   * Care under A.A.C. R9-10-816, …).
   * The Washington adult family home dementia specialty is staff training
   * (RCW 70.128.230(5), WAC 388-112A-0490). It is not this designation.
   * `care-level` is a state file that is not that designation.
   */
  kind: MemoryCareBasisKind;
  label: string;
  /** Long office name for the source line. */
  regulator: string;
  regulatorShort: string;
  sourceUrl: string | null;
  quote: string | null;
  /** YYYY-MM-DD from state_records_checked_at, when that check has been stored. */
  checkedOn: string | null;
};

export const MEMORY_CARE_BASIS_UNRECORDED =
  "Memory-care basis not yet recorded from the state file.";

/** A home without a recorded basis does not get a memory-care sentence. */
export function basisLineVisible(basis: MemoryCareBasis): boolean {
  if (/not yet recorded/i.test(basis.label)) return false;
  if (!basis.recorded && /memory[\s-]?care/i.test(basis.label)) return false;
  return true;
}

/** WA home with no DSHS dementia contract or certification. Do not call this "not yet recorded." */
export const WA_NO_DEMENTIA_DESIGNATION =
  "Washington DSHS does not list a Specialized Dementia Care contract or Memory Care Certified status for this home.";

/**
 * Adult family homes have no DSHS memory-care certification or contract.
 * The dementia specialty is a training credential and does not qualify.
 */
export const WA_AFH_NO_MC_BASIS =
  "Washington DSHS does not certify adult family homes for memory care, and StarlynnCare has not confirmed a memory-care program at this address.";

/**
 * Staff-training credential on an adult family home. It does not confirm
 * the home accepts residents with dementia, and it is not a secured unit.
 */
export const WA_AFH_ACCEPTS_DEMENTIA_BASIS =
  "Washington DSHS lists this adult family home as trained to care for residents with dementia. That is staff training, not a secured memory-care unit, and StarlynnCare has not confirmed a memory-care program at this address.";

export const CONFIRMED_ACCEPTS_CHIP = "Confirmed: accepts residents with dementia";

export const CONFIRMED_ACCEPTS_SECTION =
  "Confirmed to accept residents with dementia (no secured unit)";

export const CONFIRMED_ACCEPTS_JSONLD =
  "Confirmed: accepts residents with dementia (no secured unit)";

export const DEMENTIA_CREDENTIAL_CHIP = "Dementia credential";

export const DEMENTIA_CREDENTIAL_SECTION =
  "Homes with a dementia credential (no secured unit)";

export const DEMENTIA_CREDENTIAL_JSONLD =
  "Dementia credential (staff training; no secured unit)";

export function waCredentialFaqAnswer(name: string): string {
  return `Washington DSHS lists ${name} as an adult family home with a dementia specialty, a staff-training credential. That doesn't confirm it currently accepts residents with dementia, it isn't certified for memory care, and it has no confirmed secured unit, so ask the home directly about dementia care, wandering, exit doors, and overnight staff.`;
}

/** Stored value from migration 0087. Not a Pennsylvania designation and not memory care. */
export const ACCEPTS_DEMENTIA_NO_SECURED_UNIT = "accepts_dementia_no_secured_unit";

export const WA_TOLD_US_ACCEPTS_BASIS =
  "The home told StarlynnCare it accepts residents with dementia but has no secured or dedicated memory-care unit.";

export function waToldUsFaqAnswer(name: string): string {
  return `Yes. ${name} told StarlynnCare it accepts residents with dementia, but it has no secured or dedicated memory-care unit, so ask the home about wandering, exit doors, and overnight staff.`;
}

export type DementiaAcceptanceTier =
  | "memory-care"
  | "confirmed-accepts"
  | "credential"
  | "neither";

export const WA_OPERATOR_PROGRAM_LABEL =
  "The operator's own page for this address describes a memory-care program.";

export type MemoryCareBasisInput = {
  state_code: string;
  memory_care_disclosure_source?: string | null;
  memory_care_designation?: string | null;
  memory_care_disclosure_filed?: boolean | null;
  /** Deficiency codes/descriptions from the inspection record (e.g. 87705). */
  caCitationTexts?: string[] | null;
  ca_memory_care_designation_basis?: CaMemoryCareDesignationBasis | null;
  /** CA: CDSS FacilityDetail CLIENTSERVED values, verbatim. Only 983 is a dementia basis. */
  ca_cdss_client_served?: string[] | null;
  ca_cdss_client_served_checked_at?: string | null;
  mc_designation_type?: string | null;
  mce_endorsed?: boolean | null;
  mce_evidence?: string | null;
  wa_memory_care_certified?: boolean | null;
  wa_earc_sdc_contracted?: boolean | null;
  wa_dementia_care_contract?: boolean | null;
  /**
   * Raw DSHS training flag (ArcGIS Speciality / SPDE). About 98.5% of
   * operating adult family homes hold it. Never a memory-care basis.
   */
  wa_dementia_specialty?: boolean | null;
  /** DSHS facility type. Adult family homes are `AFH`. */
  wa_facility_type?: string | null;
  /** Operator page for this address. Counts only together with the source URL. */
  mc_program_confirmed?: boolean | null;
  mc_program_source_url?: string | null;
  mc_program_quote?: string | null;
  /** Phone call or operator page that backs the Washington 2b designation. */
  mc_review_notes?: string | null;
  /** DSHS contract strings from the ALF directory. */
  wa_contract_types?: string[] | null;
  tx_alzheimer_certified?: boolean | null;
  tx_alzheimer_cert_no?: string | null;
  il_dementia_program_flag?: boolean | null;
  mn_dementia_care_licensed?: boolean | null;
  mo_alzheimer_scu?: boolean | null;
  az_memory_care_endorsed?: boolean | null;
  /** Unused column. HB2764 did not create a separate Memory Care subclass. */
  az_mc_subclass?: boolean | null;
  az_license_level?: string | null;
  /** Used only for the Arizona fallback chip when the level is not Directed Care. */
  license_type?: string | null;
  care_category?: CareCategory | null;
  state_records_checked_at?: string | null;
  /** Colorado care setting. Nursing homes are CMS-certified, not CDPHE-licensed. */
  co_care_setting?: "ALR" | "NH" | null;
  /**
   * Utah UGRC facility-layer locked-unit count. Pennsylvania stores a count
   * in the same column; only Utah uses it as a memory-care basis.
   */
  secure_beds?: number | null;
  /** Official facility record. Used for a Colorado nursing home's Care Compare link. */
  source_url?: string | null;
  /**
   * Listing flag. A name match must never set this for WA. When false, copy
   * must not imply the home is memory care.
   */
  serves_memory_care?: boolean | null;
};

const CA_CITATION =
  "California CDSS cited this home under the dementia-care rules, sections 87705 or 87706.";

export const AZ_DIRECTED_CARE_LABEL = AZ_MC_LEVEL1_LABEL;

const SOURCE_LABELS: Record<string, string> = {
  "ADHS Directed Care License": AZ_DIRECTED_CARE_LABEL,
  "MN ALRC ALDC": "Minnesota licenses this home for assisted living with dementia care.",
  "§87705/§87706 citation": CA_CITATION,
  "DHSS Alzheimer's SCU Disclosure §198.510":
    "Missouri DHSS has an Alzheimer's special care unit disclosure on file under section 198.510.",
  "DHSS ALF** license (§198.073.6 RSMo)":
    "Missouri licenses this home as assisted living with an Alzheimer's special care disclosure under section 198.073.6.",
  "WA DSHS Dementia Care Contract": "Washington DSHS lists a dementia care contract for this home.",
};

/** Ingest tokens and review notes. Not sentences from a state file. */
const EVIDENCE_TOKENS = new Set([
  "providers_csv",
  "name hint",
  "name match",
  "css portal",
  "pra list",
]);

const CA_BASIS_LABEL: Record<CaMemoryCareDesignationBasis, string | null> = {
  self_identified: null,
  dementia_training_compliance: CA_CITATION,
  secured_perimeter: "A California inspection record notes a secured perimeter at this home.",
  hospice_waiver: "California records a hospice waiver for this home.",
  multiple: "California records more than one memory-care basis for this home.",
};

function isManualReview(source: string): boolean {
  return source.trim().toLowerCase().startsWith("manual review");
}

function proseQuote(evidence: string | null | undefined): string | null {
  const text = evidence?.trim();
  if (!text) return null;
  if (EVIDENCE_TOKENS.has(text.toLowerCase())) return null;
  if (text.length < 40 || !text.includes(" ")) return null;
  return text;
}

/** CDSS client type 983 is "RCFE / DEMENTIA". 935 (ELDERLY) is not a basis. */
export const CA_DEMENTIA_CLIENT_CODE = "983";

export const CA_DEMENTIA_CLIENT_LABEL =
  "California CDSS lists this home's client type as 983 - RCFE / Dementia, which means it accepts residents with dementia. That is not a memory care designation.";

/** Card chip for CA client type 983. Never counted as memory care. */
export const CA_ACCEPTS_DEMENTIA_CHIP = "Accepts residents with dementia";

export function hasCaDementiaClientCode(values: string[] | null | undefined): boolean {
  return (values ?? []).some((v) => {
    const code = v?.trim().split(/\s*-\s*/)[0];
    return code === CA_DEMENTIA_CLIENT_CODE;
  });
}

function hasCaDementiaRule(value: string | null | undefined): boolean {
  return /87705|87706/.test(value ?? "");
}

function waContractImpliesDementia(types: string[] | null | undefined): boolean {
  return (types ?? []).some((t) => /dementia|memory care|sdc/i.test(t));
}

function isWaAdultFamilyHome(facility: MemoryCareBasisInput): boolean {
  return (
    facility.state_code === "WA" &&
    (facility.wa_facility_type ?? "").trim().toUpperCase() === "AFH"
  );
}

/**
 * Washington tier 2b. The designation alone is not enough: a quote or a
 * review note has to record what the home said. Never a memory-care basis.
 */
export function waToldUsAcceptsDementia(facility: MemoryCareBasisInput): boolean {
  if (facility.state_code !== "WA") return false;
  if (facility.mc_designation_type !== ACCEPTS_DEMENTIA_NO_SECURED_UNIT) return false;
  return Boolean(facility.mc_program_quote?.trim() || facility.mc_review_notes?.trim());
}

/** Operator's own page for this address. The training specialty never qualifies. */
function waOperatorConfirmed(facility: MemoryCareBasisInput): boolean {
  return (
    facility.mc_program_confirmed === true &&
    Boolean(facility.mc_program_source_url?.trim())
  );
}

function texasLabel(certNo: string | null | undefined): string {
  const no = certNo?.trim();
  return no
    ? `Texas HHSC lists Alzheimer certification ${no} for this home.`
    : "Texas HHSC lists an Alzheimer certification for this home.";
}

export function memoryCareBasis(facility: MemoryCareBasisInput): MemoryCareBasis {
  const office = regulatorFor(facility.state_code);
  const basis: MemoryCareBasis = {
    recorded: false,
    kind: "none",
    label: MEMORY_CARE_BASIS_UNRECORDED,
    regulator: office?.long ?? "State regulator",
    regulatorShort: office?.short ?? "State",
    sourceUrl: office?.portalUrl ?? null,
    quote: null,
    checkedOn: facility.state_records_checked_at?.slice(0, 10) ?? null,
  };

  const recorded = (
    label: string,
    quote?: string | null,
    kind: MemoryCareBasisKind = "memory-care",
  ): MemoryCareBasis => ({
    ...basis,
    recorded: true,
    kind,
    label,
    quote: quote ?? null,
  });

  const source = facility.memory_care_disclosure_source?.trim() || null;

  // An adult family home has no DSHS memory-care certification or contract.
  // Only the operator's own page for this address qualifies, whatever
  // serves_memory_care says and whatever the dementia-specialty flag says.
  if (isWaAdultFamilyHome(facility)) {
    if (waOperatorConfirmed(facility)) {
      return recorded(WA_OPERATOR_PROGRAM_LABEL, facility.mc_program_quote ?? null);
    }
    if (waToldUsAcceptsDementia(facility)) {
      return { ...basis, label: WA_TOLD_US_ACCEPTS_BASIS };
    }
    if (facility.wa_dementia_specialty === true) {
      return { ...basis, label: WA_AFH_ACCEPTS_DEMENTIA_BASIS };
    }
    return { ...basis, label: WA_AFH_NO_MC_BASIS };
  }

  // The loader files this flag only when the state's own record has it. A state
  // with no flag never gets a label, whatever the row says.
  const online = onlineState(facility.state_code);
  if (online) {
    return online.memoryCare && facility.memory_care_disclosure_filed !== false && source
      ? recorded(online.memoryCare.basis)
      : { ...basis, label: `${online.agencyLong} does not list a memory care flag for this home.` };
  }

  // CDPHE licenses assisted living, but it does not publish a facility-level
  // Secure Environment roster. A name, a chain, or a directory listing is not
  // a state file. Show a basis only when that file is stored on the row.
  if (facility.state_code === "CO") {
    if (facility.co_care_setting === "NH") {
      const careCompare = facility.source_url?.trim();
      return {
        ...basis,
        regulator: "Centers for Medicare & Medicaid Services",
        regulatorShort: "CMS",
        sourceUrl:
          careCompare && careCompare.startsWith("http")
            ? careCompare
            : "https://www.medicare.gov/care-compare/",
      };
    }
    return basis;
  }

  if (source && !isManualReview(source) && source !== "PA DHS HSD bulk export") {
    if (source === "TX HHSC Alzheimer Certification") {
      return recorded(texasLabel(facility.tx_alzheimer_cert_no));
    }
    if (source === "ADHS Directed Care License") {
      if (azDirectedCareLicense(facility.az_license_level)) {
        return recorded(AZ_DIRECTED_CARE_LABEL);
      }
    } else {
      const known = SOURCE_LABELS[source];
      if (known) return recorded(known);
      return recorded(`The state file names this home's memory-care source as ${source}.`);
    }
  }

  if (facility.mc_designation_type === "Secure Dementia Care Unit") {
    return recorded("Pennsylvania DHS lists this home as a secure dementia care unit.");
  }
  if (facility.mc_designation_type === "Special Care") {
    return recorded(
      "Pennsylvania DHS lists this home as special care, the assisted-living dementia designation.",
    );
  }

  const caBasis = facility.ca_memory_care_designation_basis;
  if (caBasis) {
    const label = CA_BASIS_LABEL[caBasis];
    if (label) return recorded(label);
  }

  const designation = facility.memory_care_designation ?? "";
  if (hasCaDementiaRule(designation)) {
    return recorded(CA_CITATION);
  }
  if ((facility.caCitationTexts ?? []).some((text) => hasCaDementiaRule(text))) {
    return recorded(CA_CITATION);
  }
  // CDSS §1569.627 disclosure is a state file. The live column
  // ca_memory_care_designation_basis was never applied, so this boolean is
  // the stored basis when the 87705 source string is missing.
  // Client type 983 says the home accepts residents with dementia. It is a
  // state record, but not a memory care designation, so it is a care level
  // and is never counted as memory care (MEMORY.md 2026-12-15).
  if (facility.state_code === "CA" && hasCaDementiaClientCode(facility.ca_cdss_client_served)) {
    return {
      ...recorded(CA_DEMENTIA_CLIENT_LABEL, null, "care-level"),
      checkedOn:
        facility.ca_cdss_client_served_checked_at?.slice(0, 10) ?? basis.checkedOn,
    };
  }
  if (facility.state_code === "CA" && facility.memory_care_disclosure_filed) {
    return recorded(
      "California CDSS has a dementia-care disclosure on file for this home under Health and Safety Code section 1569.627.",
    );
  }

  if (facility.mce_endorsed) {
    return recorded(
      "Oregon DHS lists a memory care endorsement for this home under ORS 443.886.",
      proseQuote(facility.mce_evidence),
    );
  }

  if (facility.wa_memory_care_certified) {
    return recorded("Washington DSHS lists this home as memory-care certified.");
  }
  if (facility.wa_earc_sdc_contracted || facility.wa_dementia_care_contract) {
    return recorded("Washington DSHS lists a specialized dementia care contract for this home.");
  }
  if (waContractImpliesDementia(facility.wa_contract_types)) {
    return recorded("Washington DSHS lists a specialized dementia care contract for this home.");
  }
  if (facility.state_code === "WA" && waOperatorConfirmed(facility)) {
    return recorded(WA_OPERATOR_PROGRAM_LABEL, facility.mc_program_quote ?? null);
  }
  if (waToldUsAcceptsDementia(facility)) {
    return { ...basis, label: WA_TOLD_US_ACCEPTS_BASIS };
  }

  if (facility.tx_alzheimer_certified) {
    return recorded(texasLabel(facility.tx_alzheimer_cert_no));
  }
  if (facility.il_dementia_program_flag) {
    return recorded(
      "Illinois IDPH lists an Alzheimer's Special Care Program for this home on the LLCS facility lookup.",
    );
  }
  if (facility.mn_dementia_care_licensed) {
    return recorded("Minnesota licenses this home for assisted living with dementia care.");
  }
  if (facility.mo_alzheimer_scu) {
    return recorded("Missouri DHSS lists an Alzheimer's special care unit for this home.");
  }
  // UGRC Licensed Health Care Facilities SECURE_BEDS. Null and 0 stay unrecorded.
  if (facility.state_code === "UT") {
    const beds = facility.secure_beds;
    if (typeof beds === "number" && Number.isFinite(beds) && beds > 0) {
      return recorded(
        `The Utah state facility record lists ${beds} secure beds at this facility.`,
      );
    }
  }
  if (azDirectedCareLicense(facility.az_license_level)) {
    return recorded(AZ_DIRECTED_CARE_LABEL);
  }

  if (facility.state_code === "AZ") {
    return {
      ...basis,
      label: listLicenseLabel({
        stateCode: "AZ",
        care_category: facility.care_category ?? "alf_general",
        license_type: facility.license_type,
        az_license_level: facility.az_license_level,
      }),
    };
  }

  if (facility.state_code === "WA" && facility.serves_memory_care === false) {
    return { ...basis, label: WA_NO_DEMENTIA_DESIGNATION };
  }

  return basis;
}

/**
 * Display tier for a Washington home. Memory care matches `memoryCareBasis`.
 * Below that, a home the operator confirmed accepts residents with dementia
 * and has no secured unit. Below that, an adult family home whose only
 * signal is the dementia-specialty training credential. The specialty
 * never says the home accepts residents, and it never puts an assisted
 * living facility in either lower tier.
 */
export function dementiaAcceptanceTier(
  facility: MemoryCareBasisInput,
): DementiaAcceptanceTier {
  if (memoryCareBasis(facility).kind === "memory-care") return "memory-care";
  if (waToldUsAcceptsDementia(facility)) return "confirmed-accepts";
  if (isWaAdultFamilyHome(facility) && facility.wa_dementia_specialty === true) {
    return "credential";
  }
  return "neither";
}
