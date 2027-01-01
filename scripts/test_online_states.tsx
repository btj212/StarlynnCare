/**
 * Why these checks exist:
 * A state in `states/online` is described by one record, and shared code reads
 * it. What could go wrong: a state shows before it is switched on, a visit with
 * no citation count reads as clean, a rule is called what the inspector found,
 * or a page borrows another state's words.
 *
 * Run: npx tsx scripts/test_online_states.tsx
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { AppRouterContext } from "next/dist/shared/lib/app-router-context.shared-runtime";
import { FacilityOfferProvider } from "../src/components/facility/offer/FacilityOfferProvider";
import { FacilityFullInspections } from "../src/components/facility/profile/FacilityFullInspections";
import { FacilityHero } from "../src/components/facility/profile/FacilityHero";
import { FacilityPeerRank } from "../src/components/facility/profile/FacilityPeerRank";
import { FacilityRecord } from "../src/components/facility/profile/FacilityRecord";
import { InspectionSummary } from "../src/components/facility/profile/InspectionSummary";
import { VisitHeading } from "../src/components/facility/profile/inspectionBlocks";
import { onlineSourceCredit } from "../src/components/facility/profile/OnlineStateNotes";
import { careSettingCopy } from "../src/lib/city-hub/careSetting";
import { findingsCopy, stateMeasuresSeverity } from "../src/lib/city-hub/findings";
import { listLicenseLabel } from "../src/lib/city-hub/licenseLabel";
import { buildCityFaqs } from "../src/lib/content/cityFaqs";
import { getRegulatorPrimer } from "../src/lib/content/regulatorPrimer";
import { isWatchStateEligible } from "../src/lib/facility-watch/paidConfig";
import { formatLicenseStatus } from "../src/lib/facility/licenseStatus";
import type { DeficiencyRow, FacilityProfile, InspectionRow } from "../src/lib/facility/loadFacilityProfile";
import { memoryCareBasis } from "../src/lib/facility/memoryCareBasis";
import { assignOffer } from "../src/lib/facility/offers";
import { visitAbsenceLabel } from "../src/lib/facility/pageCopy";
import { LICENSE_TYPE_ALLOWLIST, listingAllowed } from "../src/lib/facility/productionAllowList";
import { buildRecordBrief } from "../src/lib/facility/recordBrief";
import { recordIntro, recordText } from "../src/lib/facility/recordText";
import { visitKindLabel } from "../src/lib/facility/visitLabel";
import type { Region } from "../src/lib/regions";
import { zipLookupResult, zipPrefixToState } from "../src/lib/search/zipLookup";
import { buildFacilityDescription, buildFacilityRecordSentence } from "../src/lib/seo/meta";
import { collectStaticSitemapEntries } from "../src/lib/sitemap/buildSitemapEntries";
import { getStateHubConfig } from "../src/lib/stateHubConfigs";
import { COVERED_STATES, stateFromCode, stateFromSlug } from "../src/lib/states";
import {
  COUNT_NOT_STATED,
  liveOnlineStates,
  ONLINE_STATES,
  ONLINE_STATES_LIVE,
  onlineState,
  pendingOnlineStates,
} from "../src/lib/states/online";
import { getStateProfileConfig } from "../src/lib/states/profileConfig";
import { topTierLabel } from "../src/lib/states/severityScale";

const text = (html: string) => html.replace(/<[^>]+>/g, " ").replace(/&#x27;/g, "'").replace(/\s+/g, " ");
/** The value as text. A field that is null on purpose is left out, so a printed "null" still shows. */
const plain = (value: unknown) => JSON.stringify(value, (_, item) => item ?? undefined);
const codes = Object.keys(ONLINE_STATES);
const states = Object.values(ONLINE_STATES);
/** Words that belong to states that were here before. */
const OTHER_STATES =
  /California|CDSS|RCFE|Title 22|Type [AB]\b|Texas|HHSC|DSHS|Washington|Oregon|Minnesota|Utah|Illinois|Pennsylvania|Arizona|ADHS|Missouri|Colorado|CDPHE|undefined|null|NaN/;

// ── Every record is complete, plain and safe to print ──
for (const [key, state] of Object.entries(ONLINE_STATES)) {
  assert.equal(key, state.code);
  assert.match(state.slug, /^[a-z]+(-[a-z]+)*$/, key);
  const words = plain(state);
  assert.doesNotMatch(words, /\u2014|\u2013/, `${key}: no long dashes`);
  assert.doesNotMatch(words, OTHER_STATES, key);
  assert.ok(state.zip3.length && state.caveats.length && state.methodologySteps.length === 3 && state.faqs.length, key);
  assert.match(state.portalUrl, /^https:\/\//, key);
  assert.match(state.sourceCredit, /\{date\}/, key);
  assert.doesNotMatch(onlineSourceCredit(state.sourceCredit, null), /[{}]/, key);
  assert.match(onlineSourceCredit(state.sourceCredit, "2026-12-31T10:00:00Z"), /2026/, key);
}

// ── A registered state shows nowhere until it is switched on ──
const publicText = JSON.stringify(collectStaticSitemapEntries());
for (const code of pendingOnlineStates()) {
  const { slug } = ONLINE_STATES[code];
  assert.equal(stateFromSlug(slug), null, slug);
  assert.equal(stateFromCode(code), null, code);
  assert.equal(COVERED_STATES.some((state) => state.code === code), false, code);
  assert.equal(new RegExp(`/${slug}\\b`).test(publicText), false, `${slug} is in the sitemap`);
}
const pendingZips: Record<string, string> = { AL: "35203", FL: "33101", NY: "10001", VA: "23219" };
for (const [code, zip] of Object.entries(pendingZips)) {
  const live = ONLINE_STATES_LIVE.includes(code);
  assert.equal(zipPrefixToState(zip), live ? code : null);
  if (!live) assert.equal(zipLookupResult({ hub: { stateCode: code, citySlug: "x" }, fallbackStateCode: code }).covered, false);
}
assert.deepEqual(liveOnlineStates(["NY"]).map((state) => state.slug), ["new-york"]);
assert.deepEqual(liveOnlineStates(["ZZ"]), []);
assert.equal(onlineState("new-york")?.code, "NY");
for (const code of ["CA", "TX", "PA", "", null]) assert.equal(onlineState(code), null);

// ── next.config.ts loads states.ts without the "@/" alias; one value import with it stops the build ──
for (const file of ["src/lib/states.ts", "src/lib/states/online/index.ts", ...codes.map((code) => `src/lib/states/online/${code}.ts`)]) {
  assert.doesNotMatch(readFileSync(file, "utf8"), /^import (?!type).*from "@\//m, file);
}

// ── The publish script and the site agree on what may be listed ──
const publishRules = readFileSync("scrapers/new_state_publish.py", "utf8");
for (const state of states) {
  const rule = publishRules.match(new RegExp(`\\n    "${state.code}": Rule\\(([\\s\\S]*?)\\n    (?:"|#|\\})|\\n    "${state.code}": Rule\\((.*)\\),`));
  const body = rule?.[1] ?? rule?.[2] ?? publishRules;
  for (const type of Object.keys(state.facilityTypes)) assert.ok(body.includes(`"${type}"`), `${state.code}: ${type}`);
  for (const [status, { means }] of Object.entries(state.licenseStatuses ?? {})) {
    if (means === "other") assert.equal(body.includes(`"${status}"`), false, `${state.code}: ${status}`);
  }
}

// ── Fixtures ──
const visit = (code: string, over: Partial<InspectionRow> = {}): InspectionRow =>
  ({
    id: "v1",
    inspection_date: "2026-05-14",
    inspection_type: "Survey",
    is_complaint: false,
    complaint_id: null,
    total_deficiency_count: 0,
    narrative_summary: null,
    source_url: null,
    source_event_id: "e1",
    source_agency: `${code}-X`,
    raw_data: {},
    ...over,
  }) as InspectionRow;

const cite = (over: Partial<DeficiencyRow>): DeficiencyRow =>
  ({
    id: "d1",
    inspection_id: "v1",
    class: null,
    code: "487.7",
    severity: null,
    scope: null,
    scope_severity_code: null,
    immediate_jeopardy: false,
    description: "The home must give each resident medicine as ordered.",
    inspector_narrative: null,
    state_severity_raw: null,
    is_repeat: false,
    plan_of_correction: null,
    civil_money_penalty: null,
    status: null,
    ...over,
  }) as DeficiencyRow;

function home(code: string, insp: InspectionRow, rows: DeficiencyRow[] = []): FacilityProfile {
  const state = ONLINE_STATES[code];
  return {
    degraded: false,
    degradedReasons: [],
    facility: {
      id: "h1",
      name: "Oak House",
      city: "Example City",
      city_slug: "example-city",
      slug: "oak-house",
      state_code: code,
      care_category: "alf_general",
      facility_type: Object.keys(state.facilityTypes)[0],
      license_status: "LICENSED",
      beds: 20,
    },
    state: { slug: state.slug, code, name: state.name },
    region: null,
    county: null,
    cfg: getStateProfileConfig(code),
    inspections: [insp],
    recordInspections: [insp],
    deficienciesByInspection: new Map([[insp.id, rows]]),
    totals: {
      inspections: 1,
      deficiencies: rows.length,
      allTimeDeficiencies: rows.length,
      typeA: 0,
      typeB: 0,
      other: rows.length,
      substantiatedWithoutRows: 0,
      lastCitation: null,
      lastCitationAllTime: null,
      olderCitation: false,
      earliestInspectionDate: "2023-01-15",
      inspectionRows: 1,
      citationsByInspection: [],
      citationsByYear: {},
    },
    timeline: [],
    scopeSeverityGrid: [],
    hiddenOlderCount: 0,
    oldestHiddenYear: null,
    hasRealInspectionText: true,
    olderWindowVisits: 0,
    windowComplaints: 0,
    combinedVisitNote: null,
    snapshot: null,
    draftCohorts: null,
    photoUrls: [],
    photoSources: [],
    latestInspection: {
      date: insp.inspection_date,
      type: insp.inspection_type,
      isComplaint: insp.is_complaint,
      precision: "day",
      kindLabel: visitKindLabel(insp),
    },
    latestComplaint: null,
    memoryCareBasis: memoryCareBasis({ state_code: code }),
    waMcSignals: null,
    orMcSignals: null,
    addressSuccessor: null,
    reviews: [],
  } as unknown as FacilityProfile;
}

const noop = () => {};
const router = { back: noop, forward: noop, refresh: noop, push: noop, replace: noop, prefetch: noop };

function pageText(profile: FacilityProfile): string {
  const { facility, inspections, deficienciesByInspection, cfg } = profile;
  const offer = assignOffer(facility.id, facility.state_code);
  const stateCode = facility.state_code;
  return text(
    renderToStaticMarkup(
      createElement(
        AppRouterContext.Provider,
        { value: router as never },
        createElement(
          FacilityOfferProvider,
          { offer, facilityId: facility.id, facilityName: facility.name, stateCode },
          createElement(FacilityHero, { profile }),
          createElement(FacilityRecord, { profile }),
          createElement(FacilityFullInspections, { profile }),
          createElement(VisitHeading, {
            insp: inspections[0],
            findingCount: deficienciesByInspection.get("v1")?.length ?? 0,
            stateCode,
            cfg,
          }),
        ),
      ),
    ),
  );
}

// ── A visit with no count is never shown as clean ──
for (const code of codes) {
  const insp = visit(code, { total_deficiency_count: null });
  const profile = home(code, insp);
  const page = pageText(profile);
  assert.ok(page.split(COUNT_NOT_STATED).length >= 4, `${code}: each visit row says the count is not stated`);
  assert.match(page, /doesn\u2019t say how many citations came from 1 visit/, code);
  assert.doesNotMatch(page, /no findings|No citation on file|No citation shown|clean/i, code);
  const record = recordText(profile, code);
  assert.match(recordIntro(record, { name: "Oak House", city: "Example City", stateCode: code }), /doesn\u2019t say whether anything was cited/);
  const brief = JSON.stringify(
    buildRecordBrief({ ...profile, stateCode: code, stateName: ONLINE_STATES[code].name, hiddenNewestYear: null, today: "2027-01-01" }),
  );
  assert.doesNotMatch(brief, /no citation|nothing was cited|0 citations/i, code);
}

// ── No comparison is claimed or excused while the database has no group for the state ──
for (const code of codes) {
  assert.equal(renderToStaticMarkup(createElement(FacilityPeerRank, { profile: home(code, visit(code)) })), "", code);
}

// ── No page borrows another state's words ──
for (const code of codes) {
  const state = ONLINE_STATES[code];
  const region = {
    slug: "example-city", name: "Example City", kind: "city", citySlugs: ["example-city"],
    state: { slug: state.slug, code, name: state.name },
  } as Region;
  const copy = {
    page: pageText(home(code, visit(code), [cite({})])),
    faqs: buildCityFaqs(region, { totalCount: 5, facilitiesWithDeficiency: 2, memoryCareCount: 1 }),
    primer: getRegulatorPrimer(code),
    hub: getStateHubConfig(state.slug),
    setting: careSettingCopy(code),
    findings: findingsCopy(code),
  };
  for (const [name, value] of Object.entries(copy)) {
    assert.ok(value, `${code} ${name}`);
    assert.doesNotMatch(
      typeof value === "string" ? value : plain(value),
      OTHER_STATES,
      `${code} ${name}`,
    );
  }
  assert.doesNotMatch(JSON.stringify(copy), /\u2014.{0,40}(citation|inspect)/i, code);
  assert.equal(isWatchStateEligible(code), false, `${code}: no weekly scan, so no paid watch`);
}

// ── Florida and New York publish the rule, never what the inspector found ──
for (const code of ["FL", "NY"]) {
  const profile = home(code, visit(code, { total_deficiency_count: 1 }), [cite({})]);
  assert.equal(profile.cfg.deficiencyTextIsRuleOnly, true, code);
  assert.deepEqual(recordText(profile, code).kinds, ["rule"], code);
  const intro = recordIntro(recordText(profile, code), { name: "Oak House", city: "X", stateCode: code });
  assert.match(intro, /the rule that was cited, not what the inspector saw/, code);
  assert.match(findingsCopy(code).note, /not what the inspector found/, code);
  assert.match(pageText(profile), /See the rule cited/, code);
  assert.doesNotMatch(pageText(profile), /inspector\u2019s own words|\bfindings?\b/i, code);
}
for (const code of ["AL", "VA"]) {
  const row = cite({ inspector_narrative: "Based on record review, the home did not give one resident medicine on May 2." });
  assert.deepEqual(recordText(home(code, visit(code, { total_deficiency_count: 1 }), [row]), code).kinds, ["inspector"], code);
}

// ── New York dates are the day a report was issued ──
const meta = (stateCode: string, agency: string) => ({
  sentence: buildFacilityRecordSentence({
    citationCount: 2, inspectionCount: 3, lastInspected: "May 2026", regulatorAbbr: agency, licenseNumber: "1", stateCode,
  }),
  description: buildFacilityDescription({
    name: "Oak House", stateName: "S", stateCode, city: "X", citationCount: 2, inspectionCount: 3, agency, lastInspected: "May 2026",
  }),
  summary: text(
    renderToStaticMarkup(
      createElement(InspectionSummary, {
        stateCode, lastInspected: "May 2026", inspectionCount: 3, citationCount: 2, lastComplaintInvestigated: "Apr 2026",
      } as Parameters<typeof InspectionSummary>[0]),
    ),
  ),
});
for (const [name, value] of Object.entries(meta("NY", "DOH"))) {
  assert.match(value ?? "", /last report issued May 2026/i, name);
  assert.doesNotMatch(value ?? "", /last inspect|last visit|complaint investigation/i, name);
}
for (const code of ["VA", "CA"]) {
  const words = meta(code, "X");
  assert.match(words.sentence ?? "", /last inspected May 2026/, code);
  assert.match(words.summary, /Last inspection May 2026\. Last complaint investigation Apr 2026\./, code);
}

// ── A zero says what it leaves out, where the state leaves something out ──
for (const state of states) {
  const zero = pageText(home(state.code, visit(state.code)));
  if (state.zeroNote) assert.ok(zero.includes(state.zeroNote.replace(/\.$/, "")), `${state.code}: zero note`);
  assert.equal(visitAbsenceLabel(state.code), state.zeroNote ? "No citation shown" : "No citation on file");
}

// ── Only Florida rates a citation ──
assert.deepEqual(codes.filter(stateMeasuresSeverity), ["FL"]);
assert.equal(topTierLabel("FL", { state_severity_raw: "Class 1" } as never)?.label, "Class I");
assert.equal(topTierLabel("FL", { state_severity_raw: "Class 3" } as never), null);
assert.equal(topTierLabel("NY", { state_severity_raw: "Class 1", severity: 4 } as never), null);

// ── Dementia care: the state's own flag, or nothing ──
for (const code of codes) {
  const on = memoryCareBasis({ state_code: code, memory_care_disclosure_filed: true, memory_care_disclosure_source: "state file" });
  const off = memoryCareBasis({ state_code: code, memory_care_disclosure_filed: false, serves_memory_care: false });
  assert.equal(on.recorded, code !== "FL", code);
  assert.equal(off.recorded, false, code);
  if (code !== "FL") assert.equal(on.label, ONLINE_STATES[code].memoryCare?.basis);
}

// ── Listing, license words and visit names ──
for (const state of states) {
  const facilityType = Object.keys(state.facilityTypes)[0];
  assert.equal(listingAllowed({ stateCode: state.code, facilityType, name: "Oak Home Care" }), true, state.code);
  assert.equal(listingAllowed({ stateCode: state.code, facilityType: "Something else", name: "Oak House" }), false, state.code);
  assert.equal(state.code in LICENSE_TYPE_ALLOWLIST, false, "the peer group list is a database rule and stays as it was");
  for (const type of Object.keys(state.visitTypes)) {
    assert.notEqual(visitKindLabel(visit(state.code, { inspection_type: type })), "Annual compliance visit", type);
  }
}
const chip = (stateCode: string, license_type: string) =>
  listLicenseLabel({ stateCode, care_category: "alf_general", license_type } as Parameters<typeof listLicenseLabel>[0]);
assert.equal(chip("AL", "Congregate Specialty Care Assisted Living Facility"), "Specialty care assisted living");
assert.equal(chip("AL", "Group Assisted Living Facility"), "Assisted living");
assert.equal(chip("NY", "Enriched Housing Program; Assisted Living Residence (ALR)"), "Enriched housing");
assert.equal(formatLicenseStatus("IN REVIEW", "FL")?.label, "Licensed, renewal in review");

console.log("test_online_states: ok");
