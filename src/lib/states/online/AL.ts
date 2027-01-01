import type { OnlineState } from "./types";

export const AL: OnlineState = {
  code: "AL",
  slug: "alabama",
  name: "Alabama",

  agencyShort: "ADPH",
  agencyLong: "Alabama Department of Public Health, Bureau of Health Provider Standards",
  portalUrl: "https://dph1.adph.state.al.us/Deficiencies/",
  homeTypes: "Assisted living and specialty care assisted living",

  homeNoun: "state-licensed assisted living home",
  facilityTypes: {
    "Assisted Living Facility": "Assisted living",
    "Specialty Care Assisted Living Facility": "Specialty care assisted living",
  },
  licenseStatuses: {
    PROBATION: { label: "Probationary license", means: "probation" },
    "NOT RENEWED FOR 2027": { label: "License not renewed for 2027", means: "other" },
  },
  zip3: [[350, 352], [354, 369]],
  memoryCare: {
    basis: "The Alabama Department of Public Health licenses this home as a Specialty Care Assisted Living Facility.",
    chip: "Specialty care",
    explainer:
      "A Specialty Care Assisted Living Facility is licensed and staffed for residents whose cognitive impairment would keep them out of a regular assisted living facility.",
  },
  licenseExplainer:
    "Alabama has two licenses: assisted living, and specialty care assisted living for residents whose cognitive impairment would keep them out of a regular assisted living facility.",

  findingText: "inspector",
  visitDate: "visit",
  visitTypes: {
    Complaint: "Complaint Investigation",
    "Licensure/Complaint": "Licensure survey and complaint investigation",
    Licensure: "Licensure survey",
    "Follow Up": "Follow-up visit",
  },
  routineVisit: /^licensure/i,
  planOfCorrection: false,
  searchPages: ["https://dph1.adph.state.al.us/Deficiencies/"],

  recordNote:
    "Each citation has the rule and what the inspector wrote, from the report the Alabama Department of Public Health posts. Alabama does not rate how serious a citation is.",
  zeroNote: "Some reports ADPH posts don\u2019t list what was cited.",
  caveats: [
    "Many reports posted through about 2012 leave the citations out. Those visits say that the state\u2019s file doesn\u2019t give a count.",
    "ADPH posts the home\u2019s plan of correction as a separate file. It is not copied here.",
  ],
  sourceCredit: "Source: Alabama Department of Public Health, deficiency reports. Read {date}.",

  methodologySteps: [
    {
      n: "Step 01",
      t: "Start with the state directory",
      p: "Homes come from the Alabama Department of Public Health\u2019s directory of assisted living and specialty care assisted living facilities.",
    },
    {
      n: "Step 02",
      t: "Read each posted report",
      p: "ADPH posts a report for each survey. Each citation here shows the rule and what the inspector wrote. Alabama does not rate how serious a citation is, so no page does.",
    },
    {
      n: "Step 03",
      t: "Say what the file leaves out",
      p: "Many reports posted through about 2012 don\u2019t list the citations. Those visits are shown without a count. They are not counted as visits with no citations.",
    },
  ],
  faqs: [
    {
      q: "Who inspects assisted living homes in Alabama?",
      a: "The Alabama Department of Public Health, through its Bureau of Health Provider Standards. It licenses assisted living facilities and specialty care assisted living facilities.",
    },
    {
      q: "What is a specialty care assisted living facility?",
      a: "It is an assisted living facility that Alabama licenses and staffs to care for residents whose cognitive impairment would ordinarily keep them out of a regular assisted living facility. A home that has this license says so on its page.",
    },
    {
      q: "Does Alabama rate how serious a citation is?",
      a: "No. The reports give the rule and what the inspector found, with no level. StarlynnCare does not add one.",
    },
    {
      q: "Why does a visit say the state\u2019s file doesn\u2019t give a count?",
      a: "The posted report for that visit doesn\u2019t list its citations. This is common in reports through about 2012. It does not mean that the visit found nothing.",
    },
  ],
};
