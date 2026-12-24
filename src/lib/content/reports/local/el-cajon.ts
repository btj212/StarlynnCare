import type { LocalHome, LocalReport } from "./types";

const page = (slug: string) => `/california/el-cajon/${slug}`;

const loHar: LocalHome = {
  name: "Lo-Har Senior Living",
  href: page("lo-har-senior-living-604171"),
  license: "374604171",
  beds: 68,
  visits: 60,
  citations: 36,
};
const laVidaReal: LocalHome = {
  name: "La Vida Real",
  href: page("la-vida-real-603565"),
  license: "374603565",
  beds: 177,
  visits: 32,
  citations: 16,
};
const goodSamaritan: LocalHome = {
  name: "Good Samaritan Retirement Home",
  href: page("good-samaritan-retirement-home-600950"),
  license: "374600950",
  beds: 110,
  visits: 9,
  citations: 0,
};

export const EL_CAJON: LocalReport = {
  slug: "el-cajon",
  area: "El Cajon",
  metaTitle: "El Cajon Assisted Living Inspections Compared | StarlynnCare",
  description:
    "State citations at all five El Cajon assisted living homes with 50 or more beds. Two homes in one ZIP code: 36 citations at one, none at the other.",
  headline: [
    "Two El Cajon homes, one ZIP code.",
    "One has 36 state citations.",
    "The other has none.",
  ],
  dek: "Lo-Har Senior Living and Good Samaritan Retirement Home are assisted living homes in ZIP code 92019. Lo-Har had 64 residents at its latest yearly inspection. Good Samaritan had 55. The same state office inspects both.",
  published: "2026-12-24",
  checkedLabel: "December 24, 2026",
  cited: {
    ...loHar,
    residents: 64,
    residentsOn: "2026-11-10",
    firstVisit: "2022-02-25",
    complaints: 57,
  },
  clear: {
    ...goodSamaritan,
    residents: 55,
    residentsOn: "2026-07-02",
    firstVisit: "2022-07-19",
    complaints: 2,
  },
  sameComplaint: {
    title: "Both homes had a complaint about how staff treated residents",
    intro: "The state looked into each one. The reports are 12 days apart.",
    cited: {
      date: "2023-08-30",
      result: "Substantiated",
      title: "Lo-Har Senior Living",
      text: "The complaint said a staff member handled a resident roughly and spoke to them inappropriately. A witness told the state the staff member twisted the resident’s wrists. A witness also saw a kick, which they said was to stop the resident from harming the staff member. The home agreed to terminate the staff member.",
      quote: "witnesses heard S1 using curse words against R1 multiple times",
    },
    clear: {
      date: "2023-09-11",
      result: "Not substantiated",
      title: "Good Samaritan Retirement Home",
      text: "The complaint said staff did not treat residents with dignity. The residents interviewed did not report rude staff.",
      quote: "LPA did not find any information to corroborate the allegation",
    },
  },
  citedFindings: {
    title: "What the state found at Lo-Har",
    intro: "Four of the reports behind the 36 citations. Two are from 2025 and are about events in 2022 and 2023.",
    findings: [
      {
        date: "2023-11-20",
        title: "The state found residents did not get medication as prescribed",
        text: "Staff could not say whose pills were on the floor. The state cited the home for five of 65 residents.",
        quote: "LPA Strong observed three resident rooms with medication on the floor",
      },
      {
        date: "2024-03-29",
        title: "The state found the home did not follow a doctor’s orders for a resident who was then hospitalized",
        text: "The orders covered help with eating and oxygen. The report also cites low staffing, missed showers and a urine smell. The state charged a $500 penalty. A complaint that the home neglected the resident’s medical care was not substantiated.",
        quote: "staff had falsified shower logs to falsely indicate that they had showered residents",
      },
      {
        date: "2025-05-29",
        title: "The state found staff neglect led to a stage 4 pressure injury",
        text: "The injury was found at a hospital in July 2022. The administrator said no staff knew of it. Staff said the resident had refused care since May 2022. The state charged a $500 penalty and said an additional one was under review.",
        quote: "Administrator was aware of R1 refusing care and did not take action to prevent such issues",
      },
      {
        date: "2025-08-01",
        title: "The state found a staff member assaulted a resident",
        text: "It happened in May 2023. The staff member told the state it was self-defense. The state charged a $1,000 penalty and said an additional one was under review.",
        quote: "R1 was admitted to hospital due to facial trauma and diagnosed with a nasal fracture",
      },
    ],
  },
  clearRecord: {
    title: "What the state found at Good Samaritan",
    intro: "Each dot is a day the state visited since July 2022. None led to a citation. The state has licensed the home since 2000.",
    visitGroups: [
      { count: 4, label: "yearly inspections" },
      { count: 2, label: "other days with a complaint visit, none substantiated" },
      { count: 3, label: "other days" },
    ],
    findings: [
      {
        date: "2025-09-08",
        title: "A visit about a fall the home reported",
        text: "A resident fell on August 31 while staff were helping them use the toilet, and was seriously injured. The state did not cite the home.",
        quote: "R1 received immediate medical care after the fall",
      },
      {
        date: "2026-07-02",
        title: "The latest yearly inspection",
        text: "The inspector toured each room and checked the kitchen, medication storage and files.",
        quote: "No deficiencies were cited during the inspection.",
      },
    ],
  },
  homesTitle: "All five El Cajon homes with 50 or more beds",
  homesIntro: "Citations on the state’s page for each home. Lo-Har has the most and the fewest beds. La Vida Real has the second most.",
  homes: [
    loHar,
    laVidaReal,
    {
      name: "Casa El Cajon",
      href: page("casa-el-cajon-804788"),
      license: "370804788",
      beds: 99,
      visits: 26,
      citations: 6,
    },
    {
      name: "Carroll’s Residential Care",
      href: page("carroll-s-residential-care-604690"),
      license: "374604690",
      beds: 144,
      visits: 24,
      citations: 1,
    },
    goodSamaritan,
  ],
  othersTitle: "The home with the second most citations",
  others: [
    {
      home: laVidaReal,
      note: "Licensed since December 2014.",
      findings: [
        {
          date: "2025-12-19",
          title: "The state found lack of supervision led to a resident’s broken hip",
          text: "The resident’s doctor had said they could not leave without help. The state charged $1,000 in penalties and said an additional one was under review. The resident died in September 2025. The death certificate gives heart disease as the main cause and the hip fracture as a contributing condition.",
          quote: "R1 left the facility unassisted, walked one mile and fell at a nearby supermarket which resulted in a fractured hip",
        },
        {
          date: "2025-12-22",
          title: "The state found slow answers to call buttons",
          text: "Call logs from October 2025 showed some waits of 30 to 65 minutes for one resident.",
          quote: "Staff were not responding to residents in a timely manner.",
        },
      ],
    },
  ],
  limits: [
    {
      title: "How we counted",
      text: "Visits and citations are the totals on the state’s page for each home, read on December 24, 2026. The state keeps about five years of reports there, and the newest visits may not be posted yet, so “none” means none in the visits listed now. Good Samaritan’s list starts in July 2022 and Lo-Har’s in February 2022. When the state replaces a report, it counts the citation again, so some findings can count twice.",
    },
    {
      title: "Homes that changed",
      text: "Good Samaritan had 70 beds until 2024, when it added a memory care building. Carroll’s Residential Care has held its current license since a change of ownership in July 2023. The state lists three citations under its earlier license. They are not in the count here.",
    },
    {
      title: "Why some homes get more visits",
      text: "The state visits every home for a yearly inspection and again for each complaint. A home with more complaints gets more visits and more chances to be cited. Lo-Har had 60 visits and Good Samaritan had nine.",
    },
    {
      title: "What the terms mean",
      text: "A citation is a licensing inspector’s finding. Homes can appeal. “Not substantiated” means the state did not have enough evidence to prove the complaint. It does not mean the event did not happen. In the quotes, R1, R2 and so on are residents and S1, S2 and so on are staff members.",
    },
    {
      title: "The homes’ side",
      text: "The homes’ responses on this page come from the state reports. We have not asked the homes for comment. The state’s pages show no license action pending against any of the five homes.",
    },
  ],
};
