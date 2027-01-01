import type { OnlineState } from "./types";

export const VA: OnlineState = {
  code: "VA",
  slug: "virginia",
  name: "Virginia",

  agencyShort: "VDSS",
  agencyLong: "Virginia Department of Social Services, Division of Licensing Programs",
  portalUrl:
    "https://www.dss.virginia.gov/licensed-care/search-licensing-programs/assisted-living-facility-search/",
  homeTypes: "Assisted living facilities",

  homeNoun: "state-licensed assisted living facility",
  facilityTypes: { "Assisted Living Facility": "Assisted living" },
  licenseStatuses: {
    CONDITIONAL: { label: "Conditional license", means: "open" },
    PROVISIONAL: { label: "Provisional license", means: "open" },
  },
  zip3: [[201, 201], [220, 246]],
  memoryCare: {
    basis: "The Virginia Department of Social Services lists a special care unit on this home\u2019s license.",
    chip: "Special care unit",
    explainer:
      "Virginia calls a special care unit a self-contained, secure environment for people with serious cognitive impairment due to dementia.",
  },
  licenseExplainer:
    "Virginia licenses assisted living facilities for one, two or three years. A longer license means a better record with the state. Conditional and provisional licenses last up to six months.",

  findingText: "inspector",
  visitDate: "visit",
  visitTypes: {
    Complaint: "Complaint Investigation",
    Renewal: "License renewal inspection",
    Monitoring: "Monitoring inspection",
    "Mandated monitoring": "Mandated monitoring inspection",
    Initial: "Initial licensing inspection",
    Focused: "Focused inspection",
  },
  routineVisit: /^renewal$/i,
  planOfCorrection: true,

  recordNote:
    "Each violation has the standard, what the inspector wrote and, where the state has it, the home\u2019s plan of correction. Virginia does not rate how serious a violation is.",
  caveats: [
    "Some violations have no plan of correction on the state\u2019s site.",
  ],
  sourceCredit: "Source: Virginia Department of Social Services, Division of Licensing Programs. Read {date}.",

  methodologySteps: [
    {
      n: "Step 01",
      t: "Start with the state search",
      p: "Homes come from the assisted living search run by the Virginia Department of Social Services.",
    },
    {
      n: "Step 02",
      t: "Read each inspection page",
      p: "The state posts a page for each inspection. Each violation here shows the standard, what the inspector wrote and the home\u2019s plan of correction where there is one.",
    },
    {
      n: "Step 03",
      t: "Use the state\u2019s own labels",
      p: "A home is labeled for memory care only when its license lists a special care unit. Virginia does not rate how serious a violation is, so no page does.",
    },
  ],
  faqs: [
    {
      q: "Who inspects assisted living facilities in Virginia?",
      a: "The Virginia Department of Social Services, through its Division of Licensing Programs. It posts a page for each inspection.",
    },
    {
      q: "What is a special care unit in Virginia?",
      a: "The state describes it as a self-contained, secure environment for people with serious cognitive impairment due to dementia. A home with one on its license says so on its page.",
    },
    {
      q: "What does the length of a license mean?",
      a: "Virginia gives licenses for one, two or three years, and a longer license means a better record. Conditional and provisional licenses last up to six months.",
    },
    {
      q: "Does Virginia rate how serious a violation is?",
      a: "No. The state gives the standard and what the inspector found, with no level. StarlynnCare does not add one.",
    },
  ],
};
