import type { OnlineState } from "./types";

export const FL: OnlineState = {
  code: "FL",
  slug: "florida",
  name: "Florida",

  agencyShort: "AHCA",
  agencyLong: "Florida Agency for Health Care Administration",
  portalUrl: "https://quality.healthfinder.fl.gov/Facility-Provider/ALF?&type=1",
  homeTypes: "Assisted living facilities",

  homeNoun: "state-licensed assisted living facility",
  facilityTypes: { "Assisted Living Facility": "Assisted living" },
  // Meanings: quality.healthfinder.fl.gov/about-ahca/Facility-Locator-Glossary
  licenseStatuses: {
    "IN REVIEW": { label: "Licensed, renewal in review", means: "open" },
    PROVISIONAL: { label: "Provisional license", means: "open" },
    "IN LITIGATION": { label: "License in litigation", means: "open" },
    "PROV LITIGATION": { label: "Provisional license in litigation", means: "open" },
    "PENDING DENIED RENEWAL": { label: "License renewal denied, pending", means: "other" },
    SUSPENDED: { label: "License suspended", means: "other" },
    INACTIVE: { label: "License inactive", means: "other" },
  },
  zip3: [[320, 339], [341, 342], [344, 344], [346, 347], [349, 349]],
  licenseExplainer:
    "Florida licenses assisted living facilities. The state\u2019s list does not mark which ones offer memory care, so no Florida home has a memory care label here.",

  findingText: "rule",
  visitDate: "visit",
  visitTypes: {
    Complaint: "Complaint Investigation",
    Standard: "Standard inspection",
    "F/U": "Follow-up visit",
    Monitor: "Monitoring visit",
    "Initial Licensure": "Initial licensing visit",
    Expansion: "Visit for an expansion",
    "Type not stated": "Visit, type not stated",
  },
  routineVisit: /^standard$/i,
  planOfCorrection: false,
  // Section 408.813, Florida Statutes.
  severity: {
    levels: [
      { raw: "Class 1", label: "Class I", meaning: "imminent danger, or a substantial chance of death or serious harm", serious: true },
      { raw: "Class 2", label: "Class II", meaning: "a direct threat to residents\u2019 health, safety or security", serious: true },
      { raw: "Class 3", label: "Class III", meaning: "an indirect or potential threat to residents", serious: false },
      { raw: "Class 4", label: "Class IV", meaning: "reports or forms, with no potential to harm residents", serious: false },
      { raw: "Unclassified", label: "Unclassified", meaning: null, serious: false },
    ],
    seriousTerm: "Class I or Class II",
    explainer:
      "Florida sorts citations into four classes. Class I is the most serious and Class IV is the least. Some citations have no class.",
  },
  homePageHosts: ["apps.ahca.myflorida.com"],

  recordNote:
    "Each citation shows the title of the rule and the class AHCA gave it. What the inspector wrote is in scanned documents on AHCA\u2019s site and is not copied here.",
  caveats: [
    "AHCA\u2019s table does not say whether a complaint was substantiated.",
    "A follow-up visit that cited nothing may not be in the table.",
  ],
  sourceCredit: "Source: Florida Agency for Health Care Administration, facility inspection data. Read {date}.",

  methodologySteps: [
    {
      n: "Step 01",
      t: "Start with the state list",
      p: "Homes come from the assisted living list on FloridaHealthFinder, run by the Agency for Health Care Administration.",
    },
    {
      n: "Step 02",
      t: "Show the rule and the class",
      p: "AHCA\u2019s table gives the title of each rule cited and its class. Class I is the most serious and Class IV is the least. What the inspector wrote is in scanned documents and is not copied here.",
    },
    {
      n: "Step 03",
      t: "Leave out what the state doesn\u2019t say",
      p: "The table does not say whether a complaint was substantiated, and the state\u2019s list does not mark memory care. The pages don\u2019t guess at either.",
    },
  ],
  faqs: [
    {
      q: "Who inspects assisted living facilities in Florida?",
      a: "The Agency for Health Care Administration, called AHCA. It licenses assisted living facilities and posts a table of inspections for each one.",
    },
    {
      q: "What do Class I, II, III and IV mean?",
      a: "Florida law sorts violations by risk. Class I is an imminent danger or a substantial chance of death or serious harm. Class II directly threatens residents. Class III is an indirect or potential threat. Class IV covers reports and forms with no potential to harm residents.",
    },
    {
      q: "Does a page say what the inspector found?",
      a: "No. AHCA\u2019s table has the title of the rule and its class. The inspector\u2019s report is a scanned document on AHCA\u2019s site. Each visit links to the home\u2019s page there.",
    },
    {
      q: "Which Florida homes offer memory care?",
      a: "The state\u2019s list does not say, so no Florida home has a memory care label on StarlynnCare. Ask the home whether it has a secured area and what dementia training its staff has.",
    },
  ],
};
