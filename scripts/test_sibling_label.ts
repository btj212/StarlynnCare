/**
 * A sibling card was labeling every non-Colorado home "RCFE", then every
 * short code "Licensed home". A known code now uses the state's own name.
 * The card still starts from the facility page's license chip, and a nursing
 * home uses the nursing badge on that page. An empty or unknown type is
 * "Licensed home". "RCFE" is the only all-caps label.
 *
 * Run: npx tsx scripts/test_sibling_label.ts
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { listLicenseLabel, siblingCardLicenseLabel } from "../src/lib/city-hub/licenseLabel.ts";

const ca = siblingCardLicenseLabel({
  stateCode: "CA",
  care_category: "rcfe_general",
  license_type: "RCFE",
});
assert.equal(ca, "RCFE");
assert.equal(
  ca,
  listLicenseLabel({
    stateCode: "CA",
    care_category: "rcfe_general",
    license_type: "RCFE",
  }),
);

const az = siblingCardLicenseLabel({
  stateCode: "AZ",
  care_category: "alf_general",
  license_type: "Assisted Living Home",
});
assert.equal(az, "Assisted Living Home");
assert.equal(
  az,
  listLicenseLabel({
    stateCode: "AZ",
    care_category: "alf_general",
    license_type: "Assisted Living Home",
  }),
);
assert.notEqual(az, "RCFE");

const paNursing = siblingCardLicenseLabel({
  stateCode: "PA",
  care_category: "snf_general",
  facility_type: "Nursing Home",
  license_type: null,
});
const orNursing = siblingCardLicenseLabel({
  stateCode: "OR",
  care_category: "snf_general",
  license_type: "NF",
});
assert.equal(paNursing, "Nursing home");
assert.equal(orNursing, "Nursing home");
assert.doesNotMatch(paNursing, /RCFE|assisted living|memory care/i);
assert.doesNotMatch(orNursing, /RCFE|assisted living|memory care/i);

const empty = siblingCardLicenseLabel({
  stateCode: "AZ",
  care_category: "rcfe_general",
  license_type: null,
  facility_type: null,
});
assert.equal(empty, "Licensed home");
assert.notEqual(empty, "RCFE");

const colorado = siblingCardLicenseLabel({
  stateCode: "CO",
  care_category: "alf_general",
  license_type: "ALR ONLY",
});
const coloradoEmpty = siblingCardLicenseLabel({
  stateCode: "CO",
  care_category: "alf_general",
  license_type: null,
});
assert.equal(colorado, "Assisted living");
assert.equal(coloradoEmpty, "Assisted living");

const caElderly = siblingCardLicenseLabel({
  stateCode: "CA",
  care_category: "rcfe_general",
  license_type: "RESIDENTIAL CARE ELDERLY",
});
const caElderlySpaced = siblingCardLicenseLabel({
  stateCode: "CA",
  care_category: "rcfe_memory_care",
  license_type: "residential  care   elderly",
});
assert.equal(caElderly, "RCFE");
assert.equal(caElderlySpaced, "RCFE");
assert.equal(
  listLicenseLabel({
    stateCode: "CA",
    care_category: "rcfe_general",
    license_type: "RESIDENTIAL CARE ELDERLY",
  }),
  "RCFE",
);

const waAfh = siblingCardLicenseLabel({
  stateCode: "WA",
  care_category: "unknown",
  license_type: null,
  facility_type: "AFH",
  wa_facility_type: "AFH",
});
assert.equal(waAfh, "Adult family home");
assert.notEqual(waAfh, "Care facility");

const typeB = siblingCardLicenseLabel({
  stateCode: "TX",
  care_category: "alf_memory_care",
  license_type: "TYPE B",
  facility_type: "alf",
});
const waBh = siblingCardLicenseLabel({
  stateCode: "WA",
  care_category: "alf_memory_care",
  license_type: "BH",
  facility_type: "alf",
  wa_facility_type: "ALF",
});
assert.equal(typeB, "Assisted living");
assert.equal(waBh, "Assisted living");
assert.notEqual(typeB, "TYPE B");
assert.notEqual(waBh, "BH");
assert.doesNotMatch(waBh, /boarding home/i);

const unknown = siblingCardLicenseLabel({
  stateCode: "AZ",
  care_category: "unknown",
  license_type: null,
  facility_type: "unspecified",
});
assert.equal(unknown, "Licensed home");
assert.notEqual(unknown, "Care facility");

const mnAldc = siblingCardLicenseLabel({
  stateCode: "MN",
  care_category: "alf_memory_care",
  license_type: "ALDC",
  facility_type: "Assisted Living with Dementia Care",
});
assert.equal(mnAldc, "Assisted living with dementia care license");
assert.equal(
  listLicenseLabel({
    stateCode: "MN",
    care_category: "alf_memory_care",
    license_type: "ALDC",
  }),
  "ALDC",
);

const mnNoDementia = {
  stateCode: "MN",
  care_category: "alf_general" as const,
  license_type: "AL",
  facility_type: "Assisted Living",
  mn_dementia_care_licensed: false,
};
assert.equal(
  siblingCardLicenseLabel(mnNoDementia),
  listLicenseLabel(mnNoDementia),
);
assert.equal(
  siblingCardLicenseLabel(mnNoDementia),
  "Assisted living (no dementia care license)",
);
assert.equal(
  siblingCardLicenseLabel({ ...mnNoDementia, license_type: "ALF" }),
  "Assisted living (no dementia care license)",
);

const azPersonal = {
  stateCode: "AZ",
  care_category: "unknown" as const,
  license_type: "Assisted Living Home",
  az_license_level: "Personal Care",
};
assert.equal(siblingCardLicenseLabel(azPersonal), listLicenseLabel(azPersonal));
assert.equal(siblingCardLicenseLabel(azPersonal), "Personal Care Home");

/** Publishable rows, plus the allow-list codes that are not on a live row yet. */
const published: Array<[string, Parameters<typeof siblingCardLicenseLabel>[0]]> = [
  ["Assisted Living Home", { stateCode: "AZ", care_category: "unknown", license_type: "Assisted Living Home" }],
  ["Assisted Living Center", { stateCode: "AZ", care_category: "unknown", license_type: "Assisted Living Center" }],
  ["Assisted Living Center", { stateCode: "AZ", license_type: "ALC" }],
  ["Assisted Living Home", { stateCode: "AZ", license_type: "ALH" }],
  ["RCFE", { stateCode: "CA", care_category: "rcfe_general", license_type: "RESIDENTIAL CARE ELDERLY" }],
  ["RCFE", { stateCode: "CA", care_category: "rcfe_general", license_type: "RESIDENTIAL CARE FACILITY FOR THE ELDERLY" }],
  ["RCFE", { stateCode: "CA", care_category: "rcfe_general", license_type: "RCFE" }],
  ["RCFE", { stateCode: "CA", care_category: "ccrc", license_type: "RCFE-CONTINUING CARE RETIREMENT COMMUNITY" }],
  ["RCFE", { stateCode: "CA", license_type: "RCFE-CCRC" }],
  ["Assisted living", { stateCode: "CO", care_category: "alf_memory_care", license_type: "ALR ONLY" }],
  ["Assisted living", { stateCode: "CO", care_category: "alf_memory_care", license_type: "ALR/ACF" }],
  ["Nursing home", { stateCode: "CO", care_category: "snf_dementia_scu", facility_type: "Nursing Home" }],
  ["Assisted living", { stateCode: "IL", care_category: "unknown", license_type: "ALE" }],
  ["Assisted living with dementia care license", { stateCode: "MN", care_category: "alf_memory_care", license_type: "ALDC", facility_type: "Assisted Living with Dementia Care" }],
  ["Assisted living", { stateCode: "MN", care_category: "alf_general", license_type: "AL", facility_type: "Assisted Living" }],
  ["Assisted living", { stateCode: "MN", care_category: "alf_general", license_type: "ALF" }],
  ["Assisted living", { stateCode: "MO", care_category: "unknown", mo_level_of_care: "ALF**" }],
  ["Assisted living", { stateCode: "MO", care_category: "unknown", mo_level_of_care: "ALF" }],
  ["Residential care facility", { stateCode: "MO", mo_level_of_care: "RCF" }],
  ["Residential care facility", { stateCode: "MO", mo_level_of_care: "RCF*" }],
  ["Residential care facility", { stateCode: "OR", care_category: "alf_memory_care", license_type: "RCF", or_facility_type: "RCF" }],
  ["Assisted living", { stateCode: "OR", care_category: "alf_memory_care", license_type: "ALF" }],
  ["Adult family home", { stateCode: "OR", license_type: "AFH", or_facility_type: "AFH" }],
  ["Nursing home", { stateCode: "OR", care_category: "snf_general", license_type: "NF" }],
  ["Personal care", { stateCode: "PA", care_category: "alf_memory_care", license_type: "PERSONAL CARE HOMES" }],
  ["Nursing home", { stateCode: "PA", facility_type: "Nursing Home", wa_facility_type: "NH" }],
  ["Assisted living - special care", { stateCode: "PA", care_category: "alf_memory_care", license_type: "ASSISTED LIVING - SPECIAL CARE" }],
  ["Assisted living", { stateCode: "PA", license_type: "ASSISTED LIVING" }],
  ["Assisted living", { stateCode: "TX", care_category: "alf_memory_care", license_type: "TYPE B", facility_type: "alf" }],
  ["Assisted Living Facility - Type II", { stateCode: "UT", care_category: "unknown", license_type: "Assisted Living Facility - Type II" }],
  ["Assisted Living Facility - Type I", { stateCode: "UT", license_type: "Assisted Living Facility - Type I" }],
  ["Nursing home", { stateCode: "UT", license_type: "Nursing Care Facility" }],
  ["Adult family home", { stateCode: "WA", care_category: "unknown", facility_type: "AFH", wa_facility_type: "AFH" }],
  ["Assisted living", { stateCode: "WA", care_category: "alf_memory_care", license_type: "BH", facility_type: "alf", wa_facility_type: "ALF" }],
  ["Assisted living", { stateCode: "WA", license_type: "ALF", wa_facility_type: "ALF" }],
  ["Assisted living", { stateCode: "WA", license_type: "BH/ALF" }],
];
for (const [expected, input] of published) {
  const label = siblingCardLicenseLabel(input);
  assert.equal(label, expected, JSON.stringify(input));
  assert.doesNotMatch(label, /memory care/i, label);
  if (label !== "RCFE") {
    assert.equal(label === label.toUpperCase() && /[A-Z]/.test(label), false, label);
  }
}

assert.equal(
  listLicenseLabel({
    stateCode: "OR",
    care_category: "alf_memory_care",
    license_type: "RCF",
  }),
  "RCF",
);
assert.equal(
  listLicenseLabel({
    stateCode: "PA",
    care_category: "alf_memory_care",
    license_type: "ASSISTED LIVING - SPECIAL CARE",
  }),
  "ASSISTED LIVING - SPECIAL CARE",
);
assert.equal(
  listLicenseLabel({
    stateCode: "MO",
    care_category: "unknown",
    mo_level_of_care: "RCF*",
  }),
  "RCF*",
);

const card = readFileSync("src/components/facility/profile/FacilitySiblings.tsx", "utf8");
assert.equal(card.includes('"RCFE"'), false);
assert.equal(card.includes("siblingCardLicenseLabel"), true);
assert.equal(card.includes("license_type"), true);
const hero = readFileSync("src/components/facility/profile/FacilityHero.tsx", "utf8");
assert.equal(hero.includes("listLicenseLabel"), true);

console.log("test_sibling_label: ok");
