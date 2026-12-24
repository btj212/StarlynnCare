import type { LocalHome, LocalReport } from "./types";

const page = (slug: string) => `/california/long-beach/${slug}`;

const brittanyHouse: LocalHome = {
  name: "Brittany House",
  href: page("brittany-house-320417"),
  license: "198320417",
  beds: 170,
  visits: 84,
  citations: 76,
};
const glenPark: LocalHome = {
  name: "Glen Park at Long Beach",
  href: page("glen-park-at-long-beach-602134"),
  license: "198602134",
  beds: 208,
  visits: 106,
  citations: 63,
};
const regencyPalms: LocalHome = {
  name: "Regency Palms Long Beach",
  href: page("regency-palms-long-beach-602567"),
  license: "198602567",
  beds: 91,
  visits: 81,
  citations: 49,
};
const croftonManor: LocalHome = {
  name: "Crofton Manor Inn",
  href: page("crofton-manor-inn-671691"),
  license: "191671691",
  beds: 213,
  visits: 25,
  citations: 0,
};

export const LONG_BEACH: LocalReport = {
  slug: "long-beach",
  area: "Long Beach",
  metaTitle: "Long Beach Assisted Living Inspections Compared | StarlynnCare",
  description:
    "State citations at all 11 Long Beach assisted living homes with 50 or more beds. Two homes in one ZIP code: 63 citations at one, none at the other.",
  headline: [
    "Two Long Beach homes, one ZIP code.",
    "One has 63 state citations.",
    "The other has none.",
  ],
  dek: "Glen Park at Long Beach and Crofton Manor Inn are assisted living homes of about the same size in ZIP code 90802. The same state office inspects both.",
  published: "2026-12-24",
  checkedLabel: "December 24, 2026",
  cited: {
    ...glenPark,
    residents: 105,
    residentsOn: "2026-08-26",
    firstVisit: "2022-04-25",
    complaints: 83,
  },
  clear: {
    ...croftonManor,
    residents: 118,
    residentsOn: "2026-08-15",
    firstVisit: "2022-01-11",
    complaints: 20,
  },
  sameComplaint: {
    title: "Both homes had a complaint about cockroaches",
    intro: "The state investigated each one with an unannounced visit.",
    cited: {
      date: "2023-08-10",
      result: "Cited",
      title: "Glen Park at Long Beach",
      text: "The interview notes say six of eight residents and all four staff had seen roaches. The citation says eight of eight residents and one of three staff. The inspector saw none in the common areas that day.",
      quote: "Roaches were located in the rooms and hallways",
    },
    clear: {
      date: "2024-04-18",
      result: "Not substantiated",
      title: "Crofton Manor Inn",
      text: "The home showed seven pest control reports from the past four months. All 12 staff interviewed said they had seen no insects inside for six months, apart from gnats and flies. The inspector saw none on a tour.",
      quote: "unable to find any evidence supporting the allegation",
    },
  },
  citedFindings: {
    title: "What the state found at Glen Park",
    intro: "Five of the reports behind the 63 citations. At least three of the 63 repeat a finding from a report the state later replaced.",
    findings: [
      {
        date: "2025-01-06",
        title: "The state found an employee assaulted a resident",
        text: "The state also cited the home because an employee admitted being under the influence at work. The report says the employees were terminated.",
        quote: "an employee had physically assaulted R4",
      },
      {
        date: "2026-01-22",
        title: "The state found a staff member sexually abused a resident",
        text: "The citation says S1 kissed R1 on the neck and touched their own groin in front of R1. One of the three staff interviewed denied it. The home terminated the staff member in August 2025.",
        quote: "the department finds enough evidence to support that S1 sexually abused R1",
      },
      {
        date: "2026-06-03",
        title: "The state found medications signed off and still in the pack",
        text: "Nine medications for eight residents were still in their packs after staff initialed them as given. Records were missing for 42 doses. The administrator and four of five staff denied the allegation.",
        quote: "42 undocumented medication administrations affecting eight (8) residents",
      },
      {
        date: "2026-07-08",
        title: "The state found a resident got four medications not prescribed to them",
        text: "It happened on June 21. The home reported the error to the state on June 27.",
        quote: "staff administered (R1) Buspirone, Hydrocodone, Metformin, and Metoprolol in error",
      },
      {
        date: "2026-10-23",
        title: "The state found video of an employee pushing a resident",
        text: "The resident fell. The report says the resident did not appear to have serious injuries.",
        quote: "Staff neglected to supervise (R1), leading to physical assault by (S1)",
      },
    ],
  },
  clearRecord: {
    title: "What the state found at Crofton Manor Inn",
    intro: "Each dot is a state visit since January 2022. None led to a citation. The state has licensed the home since 1993.",
    visitGroups: [
      { count: 5, label: "yearly inspections" },
      { count: 20, label: "complaint visits, none substantiated" },
    ],
    findings: [
      {
        date: "2026-08-15",
        title: "The latest yearly inspection",
        text: "The inspector toured the home and checked rooms, the kitchen, medication records, and resident and staff files.",
        quote: "No Deficiencies were identified during this inspection visit.",
      },
    ],
  },
  homesTitle: "All 11 Long Beach homes with 50 or more beds",
  homesIntro: "Citations on the state’s page for each home. Brittany House has the most, Glen Park the second most and Regency Palms the third most.",
  homes: [
    brittanyHouse,
    glenPark,
    regencyPalms,
    {
      name: "Palmcrest Grand Residence",
      href: page("palmcrest-grand-residence-602069"),
      license: "198602069",
      beds: 262,
      visits: 62,
      citations: 32,
    },
    {
      name: "Vista del Mar Senior Living",
      href: page("vista-del-mar-senior-living-608029"),
      license: "197608029",
      beds: 300,
      visits: 105,
      citations: 28,
    },
    { name: "Bay Towers at Bixby Knolls", license: "198320315", beds: 65, visits: 21, citations: 18 },
    {
      name: "Hacienda Grande Senior Assisted Living",
      href: page("hacienda-grande-senior-assisted-living-205024"),
      license: "198205024",
      beds: 120,
      visits: 28,
      citations: 13,
    },
    { name: "Chateau Long Beach", license: "197800131", beds: 184, visits: 45, citations: 9 },
    {
      name: "Villa Redondo Care Home",
      href: page("villa-redondo-care-home-204399"),
      license: "198204399",
      beds: 80,
      visits: 40,
      citations: 3,
    },
    { name: "Regent Villa Retirement Home", license: "198602039", beds: 188, visits: 21, citations: 3 },
    croftonManor,
  ],
  othersTitle: "What the state found at Brittany House and Regency Palms",
  others: [
    {
      home: brittanyHouse,
      note: "Its current license began in February 2024.",
      findings: [
        {
          date: "2026-01-22",
          title: "The state found staff did not get timely care for a swollen foot",
          text: "The resident’s toe was later amputated. The state charged a $500 penalty and said a larger one was under review. Four of six staff said they had told the nurse and family. A witness said the nursing team never called them.",
          quote: "R1’s foot was swollen for several weeks, no one followed up with hospital visits",
        },
        {
          date: "2026-04-23",
          title: "The state found heart medications were not given for weeks at a time",
          text: "The administrator denied the allegation. The report says most of the missed doses in the logs were put down to the resident refusing.",
          quote: "routinely omitted for weeks at a time",
        },
        {
          date: "2026-08-04",
          title: "The state found staff did not reposition a resident who developed a stage 4 pressure injury",
          text: "The state charged a $500 penalty and said a larger one was under review. Two staff said they had reported the wound. The former administrator said they did not know when it was first seen.",
          quote: "facility staff failed to reposition R1 as required by residents Home Health",
        },
      ],
    },
    {
      home: regencyPalms,
      note: "Licensed since October 2018.",
      findings: [
        {
          date: "2025-05-20",
          title: "The state found a resident died after staff left them alone in a safety belt",
          text: "It happened in January 2023. The administrator confirmed the resident was left alone for about an hour and a half. The state charged a $500 penalty and said a larger one was under review.",
          quote: "R1 was left unsupervised for over 45 minutes.",
        },
        {
          date: "2026-08-06",
          title: "The state found no new fall assessment before a resident’s brain bleed",
          text: "The resident had fallen before. The state charged a $500 penalty and said a larger one was under review. The administrator denied the allegation and said the resident was not a fall risk.",
          quote: "a 12/15/25 fall causing an intracranial hemorrhage",
        },
      ],
    },
  ],
  limits: [
    {
      title: "How we counted",
      text: "Visits and citations are the totals on the state’s page for each home, read on December 24, 2026. The state keeps about five years of reports there, and the newest visits may not be posted yet, so “none” means none in the visits listed now. Crofton Manor Inn’s list starts in January 2022 and Glen Park’s in April 2022. When the state replaces a report, it counts the citation again, so some findings count twice.",
    },
    {
      title: "Why some homes get more visits",
      text: "The state visits every home for a yearly inspection and again for each complaint. A home with more complaints gets more visits and more chances to be cited.",
    },
    {
      title: "What the terms mean",
      text: "A citation is a licensing inspector’s finding. Homes can appeal. “Not substantiated” means the state did not have enough evidence to prove the complaint. It does not mean the event did not happen. In the quotes, R1 and R4 are residents and S1 is a staff member.",
    },
    {
      title: "The homes’ side",
      text: "The homes’ responses on this page come from the state reports. We have not asked the homes for comment. The state’s pages show no license action pending against any of the 11 homes.",
    },
  ],
};
