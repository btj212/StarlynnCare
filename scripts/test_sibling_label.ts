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

const card = readFileSync("src/components/facility/profile/FacilitySiblings.tsx", "utf8");
assert.equal(card.includes('"RCFE"'), false);
assert.equal(card.includes("siblingCardLicenseLabel"), true);
assert.equal(card.includes("license_type"), true);
const hero = readFileSync("src/components/facility/profile/FacilityHero.tsx", "utf8");
assert.equal(hero.includes("listLicenseLabel"), true);

console.log("test_sibling_label: ok");
