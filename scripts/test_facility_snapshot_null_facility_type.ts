/**
 * Why this test exists:
 * Migration 0089 compares facility_type with `= 'Nursing Home'`. A NULL
 * type makes that comparison NULL, and NOT NULL is NULL, so the peer
 * WHERE drops the home. Arizona, Missouri, Utah, Oregon, Illinois, and
 * some Pennsylvania homes have no facility_type, so their peer set and
 * grade come back empty. 0091 may change only that comparison, to
 * coalesce(facility_type,''), so NULL is not a nursing home.
 *
 * There is no Postgres harness here, and this test does not connect to a
 * database. It checks the function text, then checks the same fixture
 * rows as scripts/test_facility_snapshot_null_facility_type.sql. That SQL
 * file was not executed.
 *
 * Run: npx tsx scripts/test_facility_snapshot_null_facility_type.ts
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const oldPath = "supabase/migrations/0089_peer_cohort_by_memory_care.sql";
const newPath = "supabase/migrations/0091_facility_snapshot_null_facility_type.sql";
const fixturePath = "scripts/test_facility_snapshot_null_facility_type.sql";

const oldSql = readFileSync(oldPath, "utf8");
const newSql = readFileSync(newPath, "utf8");
const fixtureSql = readFileSync(fixturePath, "utf8");

const QUALIFIED = "v_fac.facility_type = 'Nursing Home'";
const QUALIFIED_FIX = "coalesce(v_fac.facility_type,'') = 'Nursing Home'";
const BARE = "facility_type = 'Nursing Home'";
const BARE_FIX = "coalesce(facility_type,'') = 'Nursing Home'";
const OLD_PREDICATE =
  "NOT (facility_type = 'Nursing Home' OR btrim(coalesce(license_type,'')) IN ('NF','Nursing Care Facility'))";
const NEW_PREDICATE =
  "NOT (coalesce(facility_type,'') = 'Nursing Home' OR btrim(coalesce(license_type,'')) IN ('NF','Nursing Care Facility'))";

function definitionFrom(sql: string): string {
  const start = sql.indexOf("CREATE OR REPLACE FUNCTION");
  assert.ok(start >= 0, "CREATE OR REPLACE FUNCTION missing");
  return sql.slice(start);
}

function functionBody(sql: string): string {
  const start = sql.indexOf("AS $function$");
  const end = sql.indexOf("$function$;");
  assert.ok(start >= 0 && end > start, "function body markers missing");
  return sql.slice(start, end + "$function$;".length);
}

/** The 0091 edit: wrap each facility_type comparison, and nothing else. */
function applyNullFacilityTypeFix(definition: string): string {
  assert.equal(definition.split(QUALIFIED).length - 1, 1);
  let next = definition.replace(QUALIFIED, QUALIFIED_FIX);
  assert.equal(next.split(BARE).length - 1, 3);
  next = next.split(BARE).join(BARE_FIX);
  assert.equal(next.includes(BARE), false);
  return next;
}

const oldDefinition = definitionFrom(oldSql);
const newDefinition = definitionFrom(newSql);
assert.equal(applyNullFacilityTypeFix(oldDefinition), newDefinition);
assert.equal(applyNullFacilityTypeFix(functionBody(oldSql)), functionBody(newSql));

const oldLines = oldDefinition.split("\n");
const newLines = newDefinition.split("\n");
assert.equal(oldLines.length, newLines.length);
const changed: string[] = [];
for (let i = 0; i < oldLines.length; i++) {
  if (oldLines[i] === newLines[i]) continue;
  const qualified = oldLines[i].includes(QUALIFIED);
  const expected = qualified
    ? oldLines[i].replace(QUALIFIED, QUALIFIED_FIX)
    : oldLines[i].replace(BARE, BARE_FIX);
  assert.equal(newLines[i], expected, `line ${i + 1} changed something other than facility_type`);
  assert.equal(oldLines[i].includes(BARE), true);
  changed.push(newLines[i].trim());
}
assert.equal(changed.length, 4);
assert.equal(changed.filter((line) => line.includes(QUALIFIED_FIX)).length, 1);
assert.equal(changed.filter((line) => line.includes(BARE_FIX)).length, 3);

assert.equal(newDefinition.includes("STABLE SECURITY DEFINER"), true);
assert.equal(newDefinition.includes("SET search_path TO 'public'"), true);
assert.equal(newDefinition.includes("GRANT "), false);
assert.equal(oldDefinition.includes("GRANT "), false);
assert.equal(newDefinition.toLowerCase().includes("owner to"), false);
assert.equal(oldDefinition.slice(oldDefinition.indexOf("$function$;")), newDefinition.slice(newDefinition.indexOf("$function$;")));
assert.equal(newSql.includes("DRAFT — Blake applies this"), true);
assert.equal(oldSql.includes(BARE_FIX), false);
assert.equal(oldSql.includes(QUALIFIED_FIX), false);
assert.ok(oldSql.split(OLD_PREDICATE).length - 1 >= 2);
assert.ok(newSql.split(NEW_PREDICATE).length - 1 >= 2);
assert.equal(fixtureSql.includes(OLD_PREDICATE), true);
assert.equal(fixtureSql.includes(NEW_PREDICATE), true);
assert.equal(fixtureSql.includes("fwvrupjgwvvzqiutwwdg"), false);
assert.equal(fixtureSql.includes("facility_snapshot("), false);

const gradeIf = "if v_sev_pct is not null and v_has_insp then";
assert.equal(oldDefinition.split(gradeIf).length - 1, 2);
assert.equal(newDefinition.split(gradeIf).length - 1, 2);
function gradeSlice(definition: string): string {
  const start = definition.indexOf("-- ── 3. Grade");
  const end = definition.indexOf("-- ── 4. Trajectory");
  assert.ok(start >= 0 && end > start);
  return definition.slice(start, end);
}
const oldGrade = gradeSlice(oldDefinition);
const newGrade = gradeSlice(newDefinition);
assert.equal(oldGrade, newGrade);
assert.equal(oldGrade.includes("facility_type"), false);

type Tri = true | false | null;

function triOr(left: Tri, right: Tri): Tri {
  if (left === true || right === true) return true;
  if (left === null || right === null) return null;
  return false;
}

function triNot(value: Tri): Tri {
  if (value === null) return null;
  return !value;
}

function licenseIsNursing(licenseType: string | null): boolean {
  const trimmed = (licenseType ?? "").trim();
  return trimmed === "NF" || trimmed === "Nursing Care Facility";
}

function typeIsNursing(facilityType: string | null, coalesceNull: boolean): Tri {
  if (!coalesceNull && facilityType === null) return null;
  return (facilityType ?? "") === "Nursing Home";
}

function nursingMatch(facilityType: string | null, licenseType: string | null, coalesceNull: boolean): Tri {
  return triOr(typeIsNursing(facilityType, coalesceNull), licenseIsNursing(licenseType));
}

/** WHERE keeps a row only when the test is true. NULL drops it. */
function elderKept(facilityType: string | null, licenseType: string | null, coalesceNull: boolean): boolean {
  return triNot(nursingMatch(facilityType, licenseType, coalesceNull)) === true;
}

/** IF v_nursing enters only when the test is true. */
function treatedAsNursing(facilityType: string | null, licenseType: string | null, coalesceNull: boolean): boolean {
  return nursingMatch(facilityType, licenseType, coalesceNull) === true;
}

assert.equal(triNot(null), null);
assert.equal(triOr(null, false), null);
assert.equal(triOr(null, true), true);
assert.equal(elderKept(null, "Assisted Living Home", false), false);
assert.equal(elderKept(null, "Assisted Living Home", true), true);
assert.equal(treatedAsNursing(null, "Assisted Living Home", false), false);
assert.equal(treatedAsNursing(null, "Assisted Living Home", true), false);
assert.equal(treatedAsNursing("Nursing Home", "Assisted Living Home", false), true);
assert.equal(treatedAsNursing("Nursing Home", "Assisted Living Home", true), true);
assert.equal(elderKept("Nursing Home", "Assisted Living Home", false), false);
assert.equal(elderKept("Nursing Home", "Assisted Living Home", true), false);
assert.equal(elderKept("RCFE", "Assisted Living Home", false), true);
assert.equal(elderKept("RCFE", "Assisted Living Home", true), true);
assert.equal(treatedAsNursing(null, "NF", false), true);
assert.equal(treatedAsNursing(null, "NF", true), true);
assert.equal(elderKept("", "Assisted Living Home", false), true);
assert.equal(elderKept("", "Assisted Living Home", true), true);

type Home = {
  id: string;
  facilityType: string | null;
  licenseType: string;
  beds: number;
  stateCode: string;
  servesMemoryCare: boolean;
};

function parseHomes(sql: string): Home[] {
  const rows = [...sql.matchAll(/^\s*\('([a-z0-9_]+)',\s*(NULL|'(?:[^']*)'),\s*'([^']*)',\s*(\d+),\s*'([A-Z]{2})',\s*(true|false)\)/gm)];
  assert.equal(rows.length, 29);
  return rows.map((match) => ({
    id: match[1],
    facilityType: match[2] === "NULL" ? null : match[2].slice(1, -1),
    licenseType: match[3],
    beds: Number(match[4]),
    stateCode: match[5],
    servesMemoryCare: match[6] === "true",
  }));
}

function bedBand(beds: number | null): string {
  if (beds == null) return "unknown";
  if (beds <= 6) return "xs";
  if (beds <= 24) return "small";
  if (beds <= 60) return "medium";
  if (beds <= 100) return "large";
  return "xl";
}

const homes = parseHomes(fixtureSql);
const ids = homes.map((home) => home.id);
assert.equal(new Set(ids).size, homes.length);

function sameCohort(home: Home): boolean {
  return home.stateCode === "AZ" && home.licenseType === "Assisted Living Home" && bedBand(home.beds) === "small";
}

function countWhere(predicate: (home: Home) => boolean): number {
  return homes.filter(predicate).length;
}

const nullTypeOld = countWhere((home) => sameCohort(home) && home.facilityType === null && elderKept(home.facilityType, home.licenseType, false));
const nullTypeNew = countWhere((home) => sameCohort(home) && home.facilityType === null && elderKept(home.facilityType, home.licenseType, true));
const nullMcOld = countWhere(
  (home) => sameCohort(home) && home.facilityType === null && home.servesMemoryCare && elderKept(home.facilityType, home.licenseType, false),
);
const nullMcNew = countWhere(
  (home) => sameCohort(home) && home.facilityType === null && home.servesMemoryCare && elderKept(home.facilityType, home.licenseType, true),
);
const typedOld = countWhere(
  (home) => sameCohort(home) && home.facilityType === "RCFE" && home.servesMemoryCare && elderKept(home.facilityType, home.licenseType, false),
);
const typedNew = countWhere(
  (home) => sameCohort(home) && home.facilityType === "RCFE" && home.servesMemoryCare && elderKept(home.facilityType, home.licenseType, true),
);

function assertedCount(name: string): number {
  const match = fixtureSql.match(new RegExp(`IF ${name} <> (\\d+) THEN`));
  assert.ok(match, name);
  return Number(match[1]);
}

assert.equal(nullTypeOld, 0);
assert.equal(nullTypeOld, assertedCount("null_type_old"));
assert.equal(nullTypeNew, 12);
assert.equal(nullTypeNew, assertedCount("null_type_new"));
assert.equal(nullMcOld, 0);
assert.equal(nullMcOld, assertedCount("null_type_mc_old"));
assert.equal(nullMcNew, 11);
assert.equal(nullMcNew, assertedCount("null_type_mc_new"));
assert.equal(typedOld, 12);
assert.equal(typedNew, 12);
assert.ok(fixtureSql.includes("IF typed_old <> 12 OR typed_new <> 12 THEN"));

const hidden = homes.find((home) => home.id === "hidden_manor");
assert.ok(hidden);
assert.equal(elderKept(hidden.facilityType, hidden.licenseType, false), false);
assert.equal(elderKept(hidden.facilityType, hidden.licenseType, true), true);
assert.equal(treatedAsNursing(hidden.facilityType, hidden.licenseType, false), false);
assert.equal(treatedAsNursing(hidden.facilityType, hidden.licenseType, true), false);

const nursing = homes.find((home) => home.id === "nursing_home");
assert.ok(nursing);
assert.equal(nursing.facilityType, "Nursing Home");
assert.equal(treatedAsNursing(nursing.facilityType, nursing.licenseType, false), true);
assert.equal(treatedAsNursing(nursing.facilityType, nursing.licenseType, true), true);
assert.equal(elderKept(nursing.facilityType, nursing.licenseType, false), false);
assert.equal(elderKept(nursing.facilityType, nursing.licenseType, true), false);

const typedIds = homes.filter((home) => home.facilityType === "RCFE").map((home) => home.id);
assert.equal(typedIds.length, 12);
for (const home of homes.filter((row) => row.facilityType === "RCFE")) {
  assert.equal(elderKept(home.facilityType, home.licenseType, false), elderKept(home.facilityType, home.licenseType, true));
  assert.equal(treatedAsNursing(home.facilityType, home.licenseType, false), treatedAsNursing(home.facilityType, home.licenseType, true));
  assert.equal(home.servesMemoryCare, true);
}

const nf = homes.find((home) => home.id === "nf_license");
assert.ok(nf);
assert.equal(treatedAsNursing(nf.facilityType, nf.licenseType, false), true);
assert.equal(treatedAsNursing(nf.facilityType, nf.licenseType, true), true);

const oldPeerIds = homes.filter((home) => sameCohort(home) && elderKept(home.facilityType, home.licenseType, false)).map((home) => home.id);
const newPeerIds = homes.filter((home) => sameCohort(home) && elderKept(home.facilityType, home.licenseType, true)).map((home) => home.id);
const added = newPeerIds.filter((id) => !oldPeerIds.includes(id)).sort();
const nullIds = homes.filter((home) => sameCohort(home) && home.facilityType === null).map((home) => home.id).sort();
assert.deepEqual(added, nullIds);
assert.equal(added.includes("hidden_manor"), true);
assert.equal(added.includes("nursing_home"), false);
assert.equal(newPeerIds.includes("other_state"), false);
assert.equal(newPeerIds.includes("other_band"), false);

/**
 * The unchanged grade rule. v_sev_pct stays null when the subject is
 * missing from the peer array, and also when half or more findings are
 * uncoded. A letter exists only when that percentile is present and the
 * home has an inspection in the window. This is the text of the IF, not
 * a call to facility_snapshot.
 */
function gradeIsSet(inPeerSet: boolean, hasInspection: boolean, uncodedHalfOrMore: boolean): boolean {
  const severityPercentilePresent = inPeerSet && !uncodedHalfOrMore;
  return severityPercentilePresent && hasInspection;
}

assert.equal(gradeIsSet(oldPeerIds.includes("hidden_manor"), true, false), false);
assert.equal(gradeIsSet(newPeerIds.includes("hidden_manor"), true, false), true);
assert.equal(gradeIsSet(true, true, true), false);
assert.equal(gradeIsSet(true, false, false), false);
assert.equal(fixtureSql.includes(gradeIf), true);

console.log("test_facility_snapshot_null_facility_type: ok");
