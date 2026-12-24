import type { LocalHome, LocalReport } from "./types";

const page = (slug: string) => `/california/hemet/${slug}`;

const citrusGardens: LocalHome = {
  name: "Citrus Gardens",
  href: page("citrus-gardens-426759"),
  license: "336426759",
  beds: 64,
  visits: 39,
  citations: 28,
};
const yorkshireVillage: LocalHome = {
  name: "Yorkshire Village",
  href: page("yorkshire-village-800223"),
  license: "331800223",
  beds: 100,
  visits: 77,
  citations: 27,
};
const cottages: LocalHome = {
  name: "Cottages at Hemet",
  href: page("cottages-at-hemet-800055"),
  license: "331800055",
  beds: 110,
  visits: 36,
  citations: 26,
};
const brookdaleSunwest: LocalHome = {
  name: "Brookdale Sunwest",
  href: page("brookdale-sunwest-426239"),
  license: "336426239",
  beds: 60,
  visits: 9,
  citations: 1,
};

export const HEMET: LocalReport = {
  slug: "hemet",
  area: "Hemet",
  metaTitle: "Hemet Assisted Living Inspections Compared | StarlynnCare",
  description:
    "State citations at all nine Hemet assisted living homes with 50 or more beds. 27 citations at Yorkshire Village, 20 of them in 2026. One at Brookdale Sunwest.",
  headline: [
    "Two assisted living homes in Hemet.",
    "One has 27 state citations.",
    "The other has one.",
  ],
  dek: "The state cited Yorkshire Village 20 times in 2026. It has cited Brookdale Sunwest once in the visits it lists, in December 2021. Yorkshire Village is licensed for 100 residents and Brookdale Sunwest for 60.",
  published: "2026-12-24",
  checkedLabel: "December 24, 2026",
  cited: {
    ...yorkshireVillage,
    residents: 95,
    residentsOn: "2026-05-14",
    firstVisit: "2021-12-07",
    complaints: 56,
  },
  clear: {
    ...brookdaleSunwest,
    residents: 35,
    residentsOn: "2026-11-12",
    firstVisit: "2021-12-28",
    complaints: 4,
  },
  sameComplaint: {
    title: "Both homes had a complaint about residents falling",
    intro: "One complaint blamed a lack of supervision. The other blamed a lack of staff.",
    cited: {
      date: "2026-12-10",
      result: "Cited",
      title: "Yorkshire Village",
      text: "One resident had nine recorded falls from 2024 to 2026, four of them in 2026. The state found the home did not update the resident’s care plan in time. Ten staff said they reminded the resident to use a walker or wheelchair and checked on them often. The state charged a $500 penalty.",
      quote: "staff members interviewed did not provide any specific fall prevention methods for R1",
    },
    clear: {
      date: "2025-11-19",
      result: "Not substantiated",
      title: "Brookdale Sunwest",
      text: "The complaint was filed in December 2021. Records showed four falls from October to December 2021. Five residents said staff were always available.",
      quote: "there is not enough evidence to say there was not enough staffing during December of 2021 or currently",
    },
  },
  citedFindings: {
    title: "What the state found at Yorkshire Village",
    intro: "Six of the 2026 reports. Twenty of the 27 citations are from 2026. Six of those 20 came from complaints filed in 2023 or 2024.",
    findings: [
      {
        date: "2026-03-17",
        title: "The state found a resident left the building twice without staff noticing",
        text: "The report gives the dates as March 10 and March 17. Both times the resident was found in brush in a field by the home, and law enforcement was called.",
        quote: "R1 Went unnoticed for over 2 hours.",
      },
      {
        date: "2026-05-07",
        title: "The state found a resident took a knife from the kitchen",
        text: "The resident followed a staff member into the kitchen in July 2024. 911 was called. The state also cited the home for giving a resident medication from another resident’s container and for not reporting it. The medication and dose were the same for both residents.",
        quote: "waved the knife around and chased one of the staff members",
      },
      {
        date: "2026-06-08",
        title: "The state found four residents in chairs they could not get out of",
        text: "The state came back the next day, found the problem was not corrected, and said it would charge penalties.",
        quote: "Residents 1, 2, 3, & 4 did not know how to release themselves from geriatric chair",
      },
      {
        date: "2026-06-30",
        title: "The state found staff neglect led to maggots in a resident’s mouth",
        text: "Hospital staff found them in May 2023, when the resident arrived unresponsive. The home had no record of oral care done or refused. The report says the resident often resisted help. The state charged a $500 penalty.",
        quote: "maggots in their mouth due to staff neglect",
      },
      {
        date: "2026-06-30",
        title: "The state found staff did not call 911 for a head injury after a fall",
        text: "The fall was on May 27, 2026. Staff said they were told to call the hospice provider first. One said they called 911 on a personal phone but had no call log, and the state was told no records matched.",
        quote: "Emergency services were not contacted for R1 after R1 sustained a hematoma as a result of a fall.",
      },
      {
        date: "2026-12-10",
        title: "The state found the home was slow to get medical help for a malnourished resident",
        text: "This is the same resident as in the May 2023 case above. Staff faxed the doctor, got no answer that day and did not follow up. They called 911 the next day. The state charged a $500 penalty.",
        quote: "did not ensure that Resident #1 received much needed medical attention in timely manner",
      },
    ],
  },
  clearRecord: {
    title: "What the state found at Brookdale Sunwest",
    intro: "Each dot is a day the state visited since December 2021. One complaint led to a citation. The state has licensed the home since November 2014.",
    visitGroups: [
      { count: 4, label: "yearly inspections" },
      { count: 4, label: "other days with a complaint visit, one citation" },
      { count: 1, label: "follow-up to a yearly inspection" },
    ],
    findings: [
      {
        date: "2021-12-28",
        title: "The state found too few staff",
        text: "Each unit had one caregiver and the two shared a medication technician. One resident needed a lift that takes two caregivers. A second allegation in the same complaint, about wait times, was not substantiated.",
        quote: "lacks sufficient staff to meet the needs of residents in care",
      },
      {
        date: "2026-11-12",
        title: "The latest yearly inspection",
        text: "The inspector toured the home and reviewed five resident files and five staff files.",
        quote: "No deficiencies were cited at the time of the visit.",
      },
    ],
  },
  homesTitle: "All nine Hemet homes with 50 or more beds",
  homesIntro: "Citations on the state’s page for each home. Citrus Gardens has the most, Yorkshire Village the second most and Cottages at Hemet the third most. They are one citation apart. Yorkshire Village has had the most visits.",
  homes: [
    citrusGardens,
    yorkshireVillage,
    cottages,
    {
      name: "Vista Montana Senior Living",
      href: page("vista-montana-senior-living-426330"),
      license: "336426330",
      beds: 120,
      visits: 37,
      citations: 14,
    },
    {
      name: "Desert Hills Memory Care Center",
      href: page("desert-hills-memory-care-center-880722"),
      license: "331880722",
      beds: 58,
      visits: 24,
      citations: 13,
    },
    {
      name: "Midtown Villa",
      href: page("midtown-villa-881004"),
      license: "331881004",
      beds: 102,
      visits: 9,
      citations: 5,
    },
    { name: "The Village", license: "336403573", beds: 452, visits: 11, citations: 1 },
    brookdaleSunwest,
    {
      name: "Hacienda Senior Living",
      href: page("hacienda-senior-living-881749"),
      license: "331881749",
      beds: 66,
      visits: 4,
      citations: 1,
    },
  ],
  othersTitle: "The homes with the most and third most citations",
  others: [
    {
      home: citrusGardens,
      note: "The visits the state lists start in December 2021.",
      findings: [
        {
          date: "2025-04-18",
          title: "The state found staff did not dress a resident’s wound and it got worse",
          text: "The wound went from stage 2 to stage 3 between September and October 2022. The state charged a $500 penalty.",
          quote: "staff never dressed the wound which caused the wound to worsen",
        },
        {
          date: "2025-09-22",
          title: "The state found staff did not step in when two residents fought",
          text: "It happened on August 1, 2025. Four of four staff said they did not see or hear it. The director said staff were making scheduled rounds.",
          quote: "Staff were unavailable to provide timely intervention, resulting in injuries to both residents.",
        },
      ],
    },
    {
      home: cottages,
      note: "The visits the state lists start in August 2021.",
      findings: [
        {
          date: "2026-03-05",
          title: "The state found the home did not call 911 in time for an injured resident",
          text: "The resident had a broken upper arm in April 2025. The state did not substantiate that neglect caused the injury.",
          quote: "Licensee did not call 911 in a timely manner when immediate medical care was needed for R1's injuries.",
        },
        {
          date: "2026-08-12",
          title: "The state found a resident was left alone for six hours after a fall",
          text: "The resident was a known fall risk. A staff member walked past the room but did not open the door.",
          quote: "unobserved and unattended for 6 hours after a fall",
        },
      ],
    },
  ],
  limits: [
    {
      title: "How we counted",
      text: "Visits and citations are the totals on the state’s page for each home, read on December 24, 2026. The state keeps about five years of reports there, and the newest visits may not be posted yet. Brookdale Sunwest’s and Yorkshire Village’s lists both start in December 2021. We read each 2026 report with a citation at Yorkshire Village and counted 20 citations. When the state replaces a report, it counts the citation again, so some findings can count twice. We found none counted twice among the 20.",
    },
    {
      title: "Why some homes get more visits",
      text: "The state visits every home for a yearly inspection and again for each complaint. A home with more complaints gets more visits and more chances to be cited. Yorkshire Village is also the larger home.",
    },
    {
      title: "What the terms mean",
      text: "A citation is a licensing inspector’s finding. Homes can appeal. “Not substantiated” means the state did not have enough evidence to prove the complaint. It does not mean the event did not happen. In the quotes, R1, R2 and so on are residents.",
    },
    {
      title: "The homes’ side",
      text: "The homes’ responses on this page come from the state reports. We have not asked the homes for comment. The state’s pages show no license action pending against any of the nine homes.",
    },
  ],
};
