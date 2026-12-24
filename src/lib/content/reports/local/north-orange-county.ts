import type { LocalHome, LocalReport } from "./types";

const whittenHeights: LocalHome = {
  name: "Whitten Heights",
  href: "/california/la-habra/whitten-heights-assisted-living-and-memory-care-4192",
  license: "306004192",
  beds: 196,
  visits: 60,
  citations: 55,
};
const sunnycrest: LocalHome = {
  name: "Sunnycrest Senior Living",
  license: "306005223",
  beds: 210,
  visits: 52,
  citations: 39,
};
const parkRegency: LocalHome = {
  name: "Park Regency Retirement Center",
  href: "/california/la-habra/park-regency-retirement-center-59",
  license: "306000059",
  beds: 168,
  visits: 22,
  citations: 34,
};
const oakmont: LocalHome = {
  name: "Oakmont of Fullerton",
  href: "/california/fullerton/oakmont-of-fullerton-6224",
  license: "306006224",
  beds: 152,
  visits: 16,
  citations: 1,
};

export const NORTH_ORANGE_COUNTY: LocalReport = {
  slug: "north-orange-county",
  area: "La Habra and Fullerton",
  metaTitle: "State Citations at Seven Assisted Living Homes in La Habra and Fullerton | StarlynnCare",
  description:
    "State citations at all seven La Habra and Fullerton assisted living homes with 100 or more beds. Whitten Heights has 55, the most. Oakmont of Fullerton has one.",
  headline: "State citations at seven assisted living homes in La Habra and Fullerton",
  dek: "Whitten Heights in La Habra has 55 citations, the most of the seven homes with 100 or more beds. Oakmont of Fullerton has one. Whitten Heights had 118 residents at its latest yearly inspection and Oakmont had 111.",
  published: "2026-12-24",
  checkedLabel: "December 24, 2026",
  cited: {
    ...whittenHeights,
    residents: 118,
    residentsOn: "2026-04-21",
    firstVisit: "2022-01-27",
    complaints: 66,
  },
  clear: {
    ...oakmont,
    residents: 111,
    residentsOn: "2026-01-30",
    firstVisit: "2022-11-23",
    complaints: 9,
  },
  sameComplaint: {
    title: "Complaints about how staff spoke to residents at both homes",
    intro: "The state investigated both complaints with unannounced visits.",
    cited: {
      date: "2025-07-31",
      result: "Cited",
      title: "Whitten Heights",
      text: "Four of 12 residents described rudeness, mockery or being ignored by staff. Two of 13 said one staff member yelled at residents. That person denied yelling and no longer works at the home.",
      quote: "multiple staff engaged in rudeness, mockery, and ignoring resident inquiries",
    },
    clear: {
      date: "2026-01-30",
      result: "Not substantiated",
      title: "Oakmont of Fullerton",
      text: "All eight staff and four of seven residents denied it. Three residents could not say. One witness said it happened.",
      quote: "LPA did not find sufficient evidence to support the above allegation",
    },
  },
  citedFindings: {
    title: "State findings at Whitten Heights",
    intro: "These are six of the state reports that cite the home.",
    findings: [
      {
        date: "2025-05-08",
        title: "The state found a resident was hurt after one with a history of aggression was left to wander",
        text: "One of three staff witnesses saw the push. The resident had a small bruise on the cheek. Both residents denied any fight. The state charged a penalty for a repeat violation.",
        quote: "the incident was caused when R2 was left to wander around the memory care",
      },
      {
        date: "2025-08-18",
        title: "The state found one elevator out for over a year and another blocked by furniture",
        text: "The state also cited the home for stained and torn furniture and for messes in memory care not cleaned in time. It charged a penalty for repeat violations.",
        quote: "the facility does not have housekeepers available for 14 hours each day",
      },
      {
        date: "2025-11-18",
        title: "The state found a resident fell multiple times with no fall plan",
        text: "The resident lived at the home for six weeks. The complaint was filed in December 2023. A second allegation, that staff were rough, was not substantiated.",
        quote: "no documented care plans on record to mitagate falls",
      },
      {
        date: "2026-07-24",
        title: "The state found a resident was smoking in a room near rooms with oxygen",
        text: "The resident denied smoking in the room. Residents nearby said they smelled smoke and that it was not new. The state charged a penalty for a repeat violation.",
        quote: "the facility did not timely and sufficiently address R1 smoking in their room",
      },
      {
        date: "2026-09-09",
        title: "The state found a resident was left exposed, with the door open, during care",
        text: "Photos from October 2025 to August 2026 showed it. Staff interviews confirmed it was an ongoing issue.",
        quote: "staff have previously been reminded to close R1's bedroom door",
      },
      {
        date: "2026-11-02",
        title: "The state found a resident was not positioned safely on chairs and fell",
        text: "The resident was bruised in July 2025. Staff said they checked on the resident regularly. The state also cited the home for giving another resident’s medical papers to a 911 crew.",
        quote: "the licensee did not ensure R1, a known fall risk, was positioned properly on chairs",
      },
    ],
  },
  clearRecord: {
    title: "State findings at Oakmont of Fullerton",
    intro: "Each dot is a day the state visited since November 2022. One complaint led to a citation. The home’s current license began in January 2023.",
    visitGroups: [
      { count: 2, label: "yearly inspections" },
      { count: 6, label: "other days with a complaint visit, one citation" },
      { count: 8, label: "other days" },
    ],
    findings: [
      {
        date: "2026-01-30",
        title: "The latest yearly inspection",
        text: "The inspector toured the home and checked the kitchen, 12 resident files, nine staff files and medication records.",
        quote: "No deficiencies were cited during this visit.",
      },
      {
        date: "2026-05-15",
        title: "The state found the home did not get timely care for a resident’s broken leg",
        text: "Hospital records put the fracture at two to three weeks before 911 was called on January 11, 2023. Two staff said they had reported a bruise about a week earlier. The state charged a penalty and said an additional one was under review. It did not substantiate that neglect caused the fracture.",
        quote: "the bruise on R1's thigh was never addressed until January 11, 2023",
      },
    ],
  },
  homesTitle: "All seven La Habra and Fullerton homes with 100 or more beds",
  homesIntro: "Citations on the state’s page for each home. Whitten Heights has the most, Sunnycrest the second most and Park Regency the third most.",
  homes: [
    whittenHeights,
    sunnycrest,
    parkRegency,
    {
      name: "Palms Retirement Center",
      href: "/california/fullerton/palms-retirement-center-6071",
      license: "306006071",
      beds: 144,
      visits: 49,
      citations: 17,
    },
    {
      name: "Fullerton Villa",
      href: "/california/fullerton/fullerton-villa-4839",
      license: "306004839",
      beds: 197,
      visits: 24,
      citations: 8,
    },
    oakmont,
    {
      name: "Morningside of Fullerton",
      href: "/california/fullerton/morningside-of-fullerton-613273",
      license: "300613273",
      beds: 712,
      visits: 12,
      citations: 1,
    },
  ],
  othersTitle: "Homes with the second and third most citations",
  others: [
    {
      home: sunnycrest,
      note: "Licensed since June 2017.",
      findings: [
        {
          date: "2024-02-15",
          title: "The state found a resident took another person’s medication and missed doses of a blood thinner",
          text: "The resident was hospitalized twice in August 2023 and had a stroke. The state’s medical expert called the missed doses a contributing factor. The home fired both medication aides.",
          quote: "R1 suffered a stroke and was diagnosed with a cerebral blood clot requiring surgery.",
        },
        {
          date: "2026-05-15",
          title: "The state found a lack of care led to a resident’s pressure injuries",
          text: "Staff first noted a heel blister on August 11, 2025. The resident went to the hospital on August 18, after the family’s representative asked.",
          quote: "Due to lack of care and supervision, R1 sustained stage 3 and unstageable pressure injuries.",
        },
      ],
    },
    {
      home: parkRegency,
      note: "The state cited it 14 times on complaint visits and 20 times on other visits.",
      findings: [
        {
          date: "2025-07-09",
          title: "The state found two staff members forced care on a resident",
          text: "The home said the resident refused care and attacked both staff. A care director said the staff did not follow protocol and should have waited. The state charged a penalty.",
          quote: "S1 and S2 forced care on R1 resulting in skin tears and a large bruise",
        },
        {
          date: "2025-12-18",
          title: "The state found too few staff to meet residents’ needs",
          text: "The complaint was filed in October 2021. A former administrator denied it and said the home met its own staffing ratio. The home told the state it has since added staff.",
          quote: "resulting in residents being left in soiled diapers",
        },
      ],
    },
  ],
  limits: [
    {
      title: "How we counted",
      text: "Visits and citations are the totals on the state’s page for each home, read on December 24, 2026. The state keeps about five years of reports there, and the newest visits may not be posted yet. Whitten Heights’ list starts in January 2022 and Oakmont’s in November 2022. When the state replaces a report, it counts the citation again, so some findings can count twice.",
    },
    {
      title: "Why some homes get more visits",
      text: "The state visits every home for a yearly inspection and again for each complaint. A home with more complaints gets more visits and more chances to be cited. Two of Oakmont’s 16 visits came before its current license began, and two were about complaints against the former license.",
    },
    {
      title: "What the terms mean",
      text: "A citation is a licensing inspector’s finding. Homes can appeal. “Not substantiated” means the state did not have enough evidence to prove the complaint. It does not mean the event did not happen. In the quotes, R1, R2 and so on are residents and S1, S2 and so on are staff members.",
    },
    {
      title: "Responses from the homes",
      text: "The homes’ responses on this page come from the state reports. We have not asked the homes for comment. The state’s pages show no license action pending against any of the seven homes.",
    },
  ],
};
