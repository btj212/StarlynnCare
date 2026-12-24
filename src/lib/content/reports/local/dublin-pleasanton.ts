import type { LocalHome, LocalReport } from "./types";

const dub = (slug: string) => `/california/dublin/${slug}`;
const ple = (slug: string) => `/california/pleasanton/${slug}`;

const emerald: LocalHome = {
  name: "Emerald Valley",
  href: dub("emerald-valley-201167"),
  license: "019201167",
  beds: 80,
  visits: 21,
  citations: 13,
};
const carefield: LocalHome = {
  name: "Carefield Pleasanton",
  href: ple("carefield-pleasanton-201039"),
  license: "019201039",
  beds: 82,
  visits: 10,
  citations: 12,
};
const parkview: LocalHome = {
  name: "The Parkview",
  href: ple("parkview-the-601283"),
  license: "015601283",
  beds: 123,
  visits: 13,
  citations: 10,
};
const creekview: LocalHome = {
  name: "Creekview Assisted Living",
  href: ple("creekview-assisted-living-200521"),
  license: "019200521",
  beds: 136,
  visits: 9,
  citations: 0,
};

export const DUBLIN_PLEASANTON: LocalReport = {
  slug: "dublin-pleasanton",
  area: "Dublin and Pleasanton",
  metaTitle: "State Citations at Six Assisted Living Homes in Dublin and Pleasanton | StarlynnCare",
  description:
    "State citations at all six Dublin and Pleasanton assisted living homes with 50 or more beds. Emerald Valley has 13, the most. Creekview has none.",
  headline: "State citations at six assisted living homes in Dublin and Pleasanton",
  dek: "Emerald Valley in Dublin has 13 citations, the most of the six homes with 50 or more beds. Creekview Assisted Living in Pleasanton has none. Emerald Valley had 66 residents at its latest yearly inspection and Creekview had 71.",
  published: "2026-12-24",
  checkedLabel: "December 24, 2026",
  cited: {
    ...emerald,
    residents: 66,
    residentsOn: "2026-08-05",
    firstVisit: "2022-05-17",
    complaints: 11,
  },
  clear: {
    ...creekview,
    residents: 71,
    residentsOn: "2026-01-21",
    firstVisit: "2022-05-13",
    complaints: 3,
  },
  citedFindings: {
    title: "State findings at Emerald Valley",
    intro: "These are five of the state reports that cite the home. The yearly inspection on August 5, 2026 found no deficiencies.",
    findings: [
      {
        date: "2024-08-02",
        title: "The state found staff did not supervise a resident who got outside at night",
        text: "It was reported to the state in June 2024 and happened at about 9:20 p.m. Staff got an alert from the resident’s wander alarm and went looking. Staff said the resident was not injured. The state also cited the home for not reporting it within 24 hours.",
        quote: "R1 was found outside the community lying face down in a bush.",
      },
      {
        date: "2025-04-23",
        title: "The state found a resident was sexually assaulted by staff",
        text: "The complaint put it in January 2023. The report describes two workers, one of them from an outside agency. Police took one into custody. One staff member said they learned of it from the police.",
        quote: "Resident was sexually assaulted by staff",
      },
      {
        date: "2025-06-06",
        title: "The state found a resident developed a pressure injury at the home",
        text: "The resident needed surgery on the wound. Caregivers told the state they had found the resident in soiled bedding more than once. On December 30, 2023, the call button was pressed at about 9 a.m. The state charged a $500 penalty and said an additional one was under review.",
        quote: "staff did not respond to R1’s call button until 1:20 p.m.",
      },
      {
        date: "2025-10-30",
        title: "The state found three staff restrained a resident in memory care",
        text: "The home investigated and ended the employment of the staff involved. A second allegation in the complaint, about a staff member being under the influence, was not substantiated.",
        quote: "the resident remained restrained overnight",
      },
      {
        date: "2026-02-19",
        title: "The state found a resident’s catheter care was late or missed",
        text: "The state reviewed video, emails and the home’s records. It had also cited the home for catheter care in July 2025. The state issued a penalty. An allegation of verbal abuse was not substantiated.",
        quote: "care was not provided as required",
      },
    ],
  },
  clearRecord: {
    title: "State findings at Creekview",
    intro: "Each dot is a day the state visited since May 2022. None led to a citation. The state has licensed the home since January 2015.",
    visitGroups: [
      { count: 4, label: "yearly inspections" },
      { count: 3, label: "other days with a complaint visit, none substantiated" },
      { count: 2, label: "visits about reports from the home" },
    ],
    findings: [
      {
        date: "2022-12-14",
        title: "A visit about a staff incident the home reported",
        text: "The state looked into an October 2022 incident involving a staff member and a resident’s hand. The inspector reviewed video and training records and cited nothing.",
        quote: "No deficiencies cited during visit.",
      },
      {
        date: "2026-01-21",
        title: "The latest yearly inspection",
        text: "The inspector toured the home and checked six apartments, the kitchen, medications, and resident and staff files.",
        quote: "No deficiencies cited during visit.",
      },
    ],
  },
  homesTitle: "All six Dublin and Pleasanton homes with 50 or more beds",
  homesIntro: "Citations on the state’s page for each home. Emerald Valley has the most, Carefield Pleasanton the second most and The Parkview the third most.",
  homes: [
    emerald,
    carefield,
    parkview,
    {
      name: "Ivy Park at Pleasanton",
      href: ple("ivy-park-at-pleasanton-201324"),
      license: "019201324",
      beds: 103,
      visits: 19,
      citations: 3,
    },
    {
      name: "Stoneridge Creek Pleasanton",
      href: ple("stoneridge-creek-pleasanton-200474"),
      license: "019200474",
      beds: 828,
      visits: 12,
      citations: 1,
    },
    creekview,
  ],
  othersTitle: "Homes with the second and third most citations",
  others: [
    {
      home: carefield,
      note: "Its current license began in August 2021.",
      findings: [
        {
          date: "2025-01-24",
          title: "The state found a resident left the home alone",
          text: "It happened on January 16, 2025. The resident’s doctor had said they could not leave alone. Police found them.",
          quote: "The door located in the back parking lot was left propped open while a vendor was bringing in their equipment.",
        },
        {
          date: "2025-08-12",
          title: "The state found hot water at 130 degrees in a resident’s bathroom",
          text: "Staff lowered it to 111.4 degrees during the inspection. The state marked the citation cleared.",
          quote: "LPA measured hot water at 130.4 degrees F in a resident's bathroom",
        },
      ],
    },
    {
      home: parkview,
      note: "Licensed since February 2007.",
      findings: [
        {
          date: "2025-12-02",
          title: "The state found a staff member grabbed a resident and tore their skin",
          text: "The home ended the staff member’s employment and trained other staff. The state marked the citation cleared.",
          quote: "S2 witnessed the incident where S3 grabbed R1's arm which caused a large skin tear on R1's right arm",
        },
        {
          date: "2026-05-14",
          title: "The state found a resident left the home alone and fell",
          text: "The resident went out a side door without a wander alert device. Their doctor had said they could not leave alone.",
          quote: "was found by local law enforcement and transported to the hospital due to unwitnessed fall",
        },
      ],
    },
  ],
  limits: [
    {
      title: "How we counted",
      text: "Visits and citations are the totals on the state’s page for each home, read on December 24, 2026. The state keeps about five years of reports there, and the newest visits may not be posted yet, so “none” means none in the visits listed now. Both homes’ lists start in May 2022. Creekview’s last listed complaint visit was in September 2022. When the state replaces a report, it counts the citation again, so some findings can count twice.",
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
      title: "Responses from the homes",
      text: "The homes’ responses on this page come from the state reports. We have not asked the homes for comment. The state’s pages show no license action pending against any of the six homes.",
    },
  ],
};
