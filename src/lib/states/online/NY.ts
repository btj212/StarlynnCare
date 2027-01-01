import type { OnlineState } from "./types";

export const NY: OnlineState = {
  code: "NY",
  slug: "new-york",
  name: "New York",

  agencyShort: "NYS DOH",
  agencyLong: "New York State Department of Health",
  portalUrl: "https://profiles.health.ny.gov/acf",
  homeTypes: "Adult homes and enriched housing programs",

  homeNoun: "state-licensed adult care home",
  facilityTypes: {
    "Adult Home": "Adult home",
    "Enriched Housing Program": "Enriched housing",
  },
  zip3: [[5, 5], [63, 63], [100, 149]],
  memoryCare: {
    basis:
      "The New York State Department of Health certifies Special Needs Assisted Living Residence beds at this home.",
    chip: "Special needs beds",
    explainer:
      "A Special Needs Assisted Living Residence serves people with special needs, including people with dementia or cognitive impairments. A home can have these beds and other beds under one roof.",
  },
  licenseExplainer:
    "New York licenses adult homes and enriched housing programs. Both give long-term residential care to five or more adults. Enriched housing is mostly for people 65 and older in apartment-style settings.",

  findingText: "rule",
  visitDate: "report-issued",
  visitTypes: {
    "Complaint Survey": "Complaint Investigation",
  },
  routineVisit: /relicensure/i,
  planOfCorrection: false,
  homePageHosts: ["profiles.health.ny.gov"],

  recordNote:
    "Each date is the day the New York State Department of Health issued the report, not the day of the visit. Each citation shows the rule that was cited. The file does not say what the inspector found.",
  zeroNote: "New York doesn\u2019t show a violation while the home disputes it.",
  caveats: [
    "The state\u2019s site covers about the last four years. Older reports are not on it.",
    "New York does not display a violation while it is under dispute, so a report with no citation means that none is displayed.",
    "New York does not rate how serious a citation is.",
  ],
  sourceCredit:
    "Source: New York State Department of Health, NYS Health Profiles. Accessed {date}. The Department makes no representation, warranty or guarantee relating to the data or analyses derived from these data.",

  methodologySteps: [
    {
      n: "Step 01",
      t: "Start with the state\u2019s profiles",
      p: "Homes come from NYS Health Profiles, where the New York State Department of Health lists adult homes and enriched housing programs.",
    },
    {
      n: "Step 02",
      t: "Show the rule that was cited",
      p: "The state gives the rule for each citation. It does not publish what the inspector found, so each page shows the rule and says so.",
    },
    {
      n: "Step 03",
      t: "Read the dates and zeros with care",
      p: "Each date is the day the report was issued. The record covers about the last four years. A violation under dispute is not displayed, so no citation means that none is displayed.",
    },
  ],
  faqs: [
    {
      q: "Who inspects adult homes in New York?",
      a: "The New York State Department of Health. It licenses adult homes and enriched housing programs, and some of them are also assisted living residences.",
    },
    {
      q: "What is a Special Needs Assisted Living Residence?",
      a: "It is a New York certification for serving people with special needs, including people with dementia or cognitive impairments. The state certifies a number of beds. A home that has these beds says so on its page.",
    },
    {
      q: "Does a page say what the inspector found?",
      a: "No. New York publishes the rule that was cited and not the finding. Ask the home for the full inspection report.",
    },
    {
      q: "Are the dates inspection dates?",
      a: "No. New York gives the day it issued each report. The visit came earlier.",
    },
    {
      q: "Does no citation mean that nothing was wrong?",
      a: "Not always. New York does not display a violation while the home disputes it, and the record goes back only about four years.",
    },
  ],
};
