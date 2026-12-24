import type { LocalHome, LocalReport } from "./types";

const page = (slug: string) => `/california/sacramento/${slug}`;

const legacyOaks: LocalHome = {
  name: "Legacy Oaks of Sacramento",
  href: page("legacy-oaks-of-sacramento-702896"),
  license: "342702896",
  beds: 160,
  visits: 59,
  citations: 79,
};
const cityCreek: LocalHome = {
  name: "City Creek Assisted Living",
  license: "342700835",
  beds: 121,
  visits: 51,
  citations: 41,
};
const goldenPond: LocalHome = {
  name: "Golden Pond Retirement Community",
  href: page("golden-pond-retirement-community-985"),
  license: "347000985",
  beds: 175,
  visits: 49,
  citations: 39,
};
const mercyMcMahon: LocalHome = {
  name: "Mercy McMahon Terrace",
  href: page("mercy-mcmahon-terrace-312763"),
  license: "340312763",
  beds: 189,
  visits: 13,
  citations: 6,
};

export const SACRAMENTO: LocalReport = {
  slug: "sacramento",
  area: "Sacramento",
  metaTitle: "Sacramento Assisted Living Inspections Compared | StarlynnCare",
  description:
    "State citations at all 12 Sacramento assisted living homes with 100 to 200 beds. Same state office: 79 citations at one home, six at another.",
  headline: [
    "Two Sacramento homes, one state office.",
    "One has 79 state citations.",
    "The other has six.",
  ],
  dek: "Legacy Oaks of Sacramento is licensed for 160 beds and Mercy McMahon Terrace for 189. The same state office inspects both. All of the Legacy Oaks citations date from its current license, which began in December 2024.",
  published: "2026-12-24",
  checkedLabel: "December 24, 2026",
  cited: {
    ...legacyOaks,
    residents: 78,
    residentsOn: "2025-12-18",
    firstVisit: "2024-12-11",
    complaints: 47,
  },
  clear: {
    ...mercyMcMahon,
    residents: 115,
    residentsOn: "2026-01-12",
    firstVisit: "2021-12-29",
    complaints: 6,
  },
  citedFindings: {
    title: "What the state found at Legacy Oaks",
    intro: "Five of the reports behind the 79 citations.",
    findings: [
      {
        date: "2025-09-25",
        title: "The state found staff took more than an hour to answer some calls",
        text: "The state reviewed 66 calls from one resident over two weeks in May 2025. Eleven took longer than 15 minutes. Four took more than an hour.",
        quote: "On 05/01/25, It took staff 2 hours and 26 minutes to address R1's call.",
      },
      {
        date: "2025-10-02",
        title: "The state found staff did not make required two-hour checks the night a resident died",
        text: "A caregiver said they saw the resident asleep at about 2 AM. Housekeeping found the resident in the morning. The death certificate lists a heart attack. A complaint about the cause of death was not substantiated.",
        quote: "a resident required two hour checks per their care plan, but did not receive these checks on the night of their death",
      },
      {
        date: "2026-05-12",
        title: "The state found the home did not have enough cash to cover its costs",
        text: "A state audit looked at the home’s finances in 2025. Its electricity bill was as much as $25,708 behind. The same report cites missed medications and residents moved without proper notice. A staff member said notice was given.",
        quote: "it appears the licensee does not have sufficient cash reserves to cover the operating cost",
      },
      {
        date: "2026-07-08",
        title: "The state found one resident missed medications 28 times in a month",
        text: "Nine medications were involved, including insulin. The state said the home did not have them available.",
        quote: "R1 was not administered prescribed medications 28 different times during the month of August 2025",
      },
      {
        date: "2026-11-30",
        title: "The state found a resident left without supervision twice in two days",
        text: "It happened on June 14 and 15. Staff found the resident on the front porch the second time. The home’s assisted living director did not count that as leaving. The state set a $1,000 penalty for a repeat violation.",
        quote: "R7 eloped from the facility and was found on the street by a bystander, who subsequently returned R7 to the facility.",
      },
    ],
  },
  clearRecord: {
    title: "What the state found at Mercy McMahon Terrace",
    intro: "Each dot is a day the state visited since December 2021. The state cited the home six times on those visits. It has licensed the home since 1990.",
    visitGroups: [
      { count: 4, label: "yearly inspections" },
      { count: 5, label: "other days with a complaint visit, for six complaints, two with a substantiated finding" },
      { count: 4, label: "other days" },
    ],
    findings: [
      {
        date: "2022-12-27",
        title: "The state found staff handled a resident roughly",
        text: "The state charged a $500 penalty. The home gave staff more training on moving residents. A complaint of physical abuse was not substantiated.",
        quote: "R1 was pulled and grabbed too hard by facility care staff, which caused R1 to sustain bruising on their body.",
      },
      {
        date: "2024-12-26",
        title: "The state found a staff member handled a resident roughly and left them soiled",
        text: "An incident report said the resident was left soiled for two hours. The home terminated the staff member.",
        quote: "S13 did not change it for 2 hours",
      },
      {
        date: "2026-01-12",
        title: "The latest yearly inspection",
        text: "The inspector found some expired canned food in the kitchen. The report says deficiencies were cited but lists none, and the state’s totals show no citation from this visit.",
        quote: "A technical violation was given and expired canned foods were removed.",
      },
    ],
  },
  homesTitle: "All 12 Sacramento homes with 100 to 200 beds",
  homesIntro: "Citations on the state’s page for each home. Legacy Oaks has the most, City Creek the second most and Golden Pond the third most.",
  homes: [
    legacyOaks,
    cityCreek,
    goldenPond,
    {
      name: "Skypark Manor",
      href: page("skypark-manor-701097"),
      license: "342701097",
      beds: 144,
      visits: 27,
      citations: 27,
    },
    {
      name: "The Chateau at River’s Edge",
      href: page("chateau-at-river-s-edge-the-700579"),
      license: "342700579",
      beds: 143,
      visits: 34,
      citations: 27,
    },
    {
      name: "ACC Maple Tree Village",
      href: page("acc-maple-tree-village-700683"),
      license: "342700683",
      beds: 125,
      visits: 34,
      citations: 21,
    },
    {
      name: "Carlton Senior Living Sacramento",
      href: page("carlton-senior-living-sacramento-701213"),
      license: "342701213",
      beds: 185,
      visits: 19,
      citations: 15,
    },
    {
      name: "Country Club Manor",
      href: page("country-club-manor-700301"),
      license: "342700301",
      beds: 112,
      visits: 36,
      citations: 12,
    },
    mercyMcMahon,
    {
      name: "Spanish Vines Assisted Living and Memory Care",
      href: page("spanish-vines-assisted-living-and-memory-care-701667"),
      license: "342701667",
      beds: 105,
      visits: 7,
      citations: 5,
    },
    {
      name: "The Woodlake",
      href: page("woodlake-the-701551"),
      license: "342701551",
      beds: 144,
      visits: 14,
      citations: 3,
    },
    {
      name: "Rose Arbor Village",
      href: page("arbor-rose-village-920317"),
      license: "345920317",
      beds: 108,
      visits: 4,
      citations: 0,
    },
  ],
  othersTitle: "The homes with the second and third most citations",
  others: [
    {
      home: cityCreek,
      note: "Licensed since August 2021.",
      findings: [
        {
          date: "2025-05-06",
          title: "The state found the home did not get timely care for a resident who missed dialysis three times",
          text: "It happened in December 2023. Staff said a medication worker was told to send the resident to the hospital and did not.",
          quote: "Facility staff did not follow this protocol when R1 missed more than two dialysis sessions.",
        },
        {
          date: "2026-05-14",
          title: "The state found a resident’s hydrocodone went missing",
          text: "The home’s own investigation found that a staff member may have taken it. The home told the police and the resident’s physician.",
          quote: "was missing from the narcotic drawer",
        },
      ],
    },
    {
      home: goldenPond,
      note: "Licensed since February 1999. The state lists its license as probationary.",
      findings: [
        {
          date: "2025-10-14",
          title: "The state found a delay in getting medical help for a resident found on the floor",
          text: "It happened in January 2025. The state also cited the home for showers with no record and a health form that was about seven years old.",
          quote: "the first person who found R1 on the floor in a puddle of urine should have contacted 911",
        },
        {
          date: "2026-09-16",
          title: "The state found the home did not keep a resident’s care free of physical or verbal abuse",
          text: "The resident said a staff member hurt their leg and hip and insulted them. The staff member had told a manager the resident was aggressive.",
          quote: "in a rough manner, causing pain to R1’s leg and hip",
        },
      ],
    },
  ],
  limits: [
    {
      title: "How we counted",
      text: "Visits and citations are the totals on the state’s page for each home, read on December 24, 2026. The state keeps about five years of reports there, and the newest visits may not be posted yet. The Mercy McMahon list starts in December 2021 and the Legacy Oaks list in December 2024. When the state replaces a report, it counts the citation again, so some findings can count twice.",
    },
    {
      title: "Why we compared these two homes",
      text: "Three homes in the chart have fewer citations than Mercy McMahon. Each has a short record. Rose Arbor Village and Spanish Vines have state visits only since early 2026, and The Woodlake since July 2025. Mercy McMahon has the lowest count among the homes with a longer record.",
    },
    {
      title: "Why some homes get more visits",
      text: "The state visits every home for a yearly inspection and again for each complaint. A home with more complaints gets more visits and more chances to be cited.",
    },
    {
      title: "What the terms mean",
      text: "A citation is a licensing inspector’s finding. Homes can appeal. “Not substantiated” means the state did not have enough evidence to prove the complaint. It does not mean the event did not happen. In the quotes, R1, R2 and so on are residents and S1, S2 and so on are staff members.",
    },
    {
      title: "The homes’ side",
      text: "The homes’ responses on this page come from the state reports. We have not asked the homes for comment. The state lists the Golden Pond license as probationary. Its pages show no license action pending against any of the 12 homes.",
    },
  ],
};
