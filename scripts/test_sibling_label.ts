/**
 * A sibling card was labeling every non-Colorado home "RCFE".
 * The card now uses the facility page's license chip, and a nursing
 * home uses the nursing badge on that page. An empty type is not RCFE.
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
  "RCF",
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
assert.equal(typeB, "Licensed home");
assert.equal(waBh, "Licensed home");
assert.notEqual(typeB, "TYPE B");
assert.notEqual(waBh, "BH");

const unknown = siblingCardLicenseLabel({
  stateCode: "AZ",
  care_category: "unknown",
  license_type: null,
  facility_type: "unspecified",
});
assert.equal(unknown, "Licensed home");
assert.notEqual(unknown, "Care facility");

/** Publishable rows, plus the allow-list codes that are not on a live row yet. */
const published: Array<[string, Parameters<typeof siblingCardLicenseLabel>[0]]> = [
  ["Assisted Living Home", { stateCode: "AZ", care_category: "unknown", license_type: "Assisted Living Home" }],
  ["Assisted Living Center", { stateCode: "AZ", care_category: "unknown", license_type: "Assisted Living Center" }],
  ["Licensed home", { stateCode: "AZ", license_type: "ALC" }],
  ["Licensed home", { stateCode: "AZ", license_type: "ALH" }],
  ["RCFE", { stateCode: "CA", care_category: "rcfe_general", license_type: "RESIDENTIAL CARE ELDERLY" }],
  ["RCFE", { stateCode: "CA", care_category: "rcfe_general", license_type: "RCFE" }],
  ["RCFE", { stateCode: "CA", care_category: "ccrc", license_type: "RCFE-CONTINUING CARE RETIREMENT COMMUNITY" }],
  ["Licensed home", { stateCode: "CA", license_type: "RCFE-CCRC" }],
  ["Assisted living", { stateCode: "CO", care_category: "alf_memory_care", license_type: "ALR ONLY" }],
  ["Assisted living", { stateCode: "CO", care_category: "alf_memory_care", license_type: "ALR/ACF" }],
  ["Nursing home", { stateCode: "CO", care_category: "snf_dementia_scu", facility_type: "Nursing Home" }],
  ["Licensed home", { stateCode: "IL", care_category: "unknown", license_type: "ALE" }],
  ["Licensed home", { stateCode: "MN", care_category: "alf_memory_care", license_type: "ALDC", facility_type: "Assisted Living with Dementia Care" }],
  ["Licensed home", { stateCode: "MN", care_category: "alf_general", license_type: "AL", facility_type: "Assisted Living" }],
  ["Licensed home", { stateCode: "MO", care_category: "unknown", mo_level_of_care: "ALF**" }],
  ["Licensed home", { stateCode: "MO", care_category: "unknown", mo_level_of_care: "ALF" }],
  ["Licensed home", { stateCode: "MO", mo_level_of_care: "RCF" }],
  ["Licensed home", { stateCode: "MO", mo_level_of_care: "RCF*" }],
  ["Licensed home", { stateCode: "OR", care_category: "alf_memory_care", license_type: "RCF", or_facility_type: "RCF" }],
  ["Licensed home", { stateCode: "OR", care_category: "alf_memory_care", license_type: "ALF" }],
  ["Licensed home", { stateCode: "OR", license_type: "AFH", or_facility_type: "AFH" }],
  ["Nursing home", { stateCode: "OR", care_category: "snf_general", license_type: "NF" }],
  ["Personal care", { stateCode: "PA", care_category: "alf_memory_care", license_type: "PERSONAL CARE HOMES" }],
  ["Nursing home", { stateCode: "PA", facility_type: "Nursing Home", wa_facility_type: "NH" }],
  ["ASSISTED LIVING - SPECIAL CARE", { stateCode: "PA", care_category: "alf_memory_care", license_type: "ASSISTED LIVING - SPECIAL CARE" }],
  ["Licensed home", { stateCode: "PA", license_type: "ASSISTED LIVING" }],
  ["Licensed home", { stateCode: "TX", care_category: "alf_memory_care", license_type: "TYPE B", facility_type: "alf" }],
  ["Assisted Living Facility - Type II", { stateCode: "UT", care_category: "unknown", license_type: "Assisted Living Facility - Type II" }],
  ["Assisted Living Facility - Type I", { stateCode: "UT", license_type: "Assisted Living Facility - Type I" }],
  ["Nursing home", { stateCode: "UT", license_type: "Nursing Care Facility" }],
  ["Adult family home", { stateCode: "WA", care_category: "unknown", facility_type: "AFH", wa_facility_type: "AFH" }],
  ["Licensed home", { stateCode: "WA", care_category: "alf_memory_care", license_type: "BH", facility_type: "alf", wa_facility_type: "ALF" }],
  ["Licensed home", { stateCode: "WA", license_type: "ALF", wa_facility_type: "ALF" }],
  ["Licensed home", { stateCode: "WA", license_type: "BH/ALF" }],
];
for (const [expected, input] of published) {
  assert.equal(siblingCardLicenseLabel(input), expected, JSON.stringify(input));
}

const card = readFileSync("src/components/facility/profile/FacilitySiblings.tsx", "utf8");
assert.equal(card.includes('"RCFE"'), false);
assert.equal(card.includes("siblingCardLicenseLabel"), true);
assert.equal(card.includes("license_type"), true);
const hero = readFileSync("src/components/facility/profile/FacilityHero.tsx", "utf8");
assert.equal(hero.includes("listLicenseLabel"), true);

console.log("test_sibling_label: ok");
