import type { LocalHome, LocalReport } from "./types";

const burlingameSeniorLiving: LocalHome = {
  name: "Burlingame Senior Living",
  href: "/california/burlingame/burlingame-senior-living-601126",
  license: "415601126",
  beds: 90,
  visits: 32,
  citations: 31,
};
const cogir: LocalHome = {
  name: "Cogir of Belmont",
  href: "/california/belmont/vista-terrace-of-belmont-601080",
  license: "415601080",
  beds: 68,
  visits: 43,
  citations: 25,
};
const hopkinsManor: LocalHome = {
  name: "Hopkins Manor",
  href: "/california/redwood-city/hopkins-manor-601140",
  license: "415601140",
  beds: 88,
  visits: 31,
  citations: 13,
};
const kensingtonPlace: LocalHome = {
  name: "Kensington Place Redwood City",
  href: "/california/redwood-city/kensington-place-redwood-city-600964",
  license: "415600964",
  beds: 67,
  visits: 16,
  citations: 2,
};

export const SAN_MATEO_COUNTY: LocalReport = {
  slug: "san-mateo-county",
  area: "San Mateo County",
  metaTitle: "San Mateo County Assisted Living Inspections Compared | StarlynnCare",
  description:
    "State citations at all nine San Mateo County assisted living homes with 50 to 99 beds. Two homes of the same size: 25 citations at one, two at the other.",
  headline: [
    "Two San Mateo County homes, one size.",
    "One has 25 state citations.",
    "The other has two.",
  ],
  dek: "Cogir of Belmont is licensed for 68 residents. Kensington Place Redwood City is licensed for 67. State reports through September 2025 call the Belmont home Vista Terrace of Belmont.",
  published: "2026-12-24",
  checkedLabel: "December 24, 2026",
  cited: {
    ...cogir,
    residents: 57,
    residentsOn: "2026-04-23",
    firstVisit: "2022-03-10",
    complaints: 18,
  },
  clear: {
    ...kensingtonPlace,
    residents: 57,
    residentsOn: "2026-10-21",
    firstVisit: "2022-07-28",
    complaints: 5,
  },
  citedFindings: {
    title: "What the state found at Cogir of Belmont",
    intro: "Six of the reports behind the 25 citations. The state cited the home six times in 2025 under one medication rule.",
    findings: [
      {
        date: "2023-05-17",
        title: "The state found the main electrical system was not kept in good repair",
        text: "The power had been out since April 24, 2023. All 36 residents were moved to other homes on April 28. The report says the home kept residents safe and comfortable during the outage.",
        quote: "the facility failed to ensure that a main electrical system was in good repair",
      },
      {
        date: "2025-02-27",
        title: "The state found a resident got morning medication more than two hours late",
        text: "It was due at 6 a.m. The report gives the time as 8:24 a.m. in one place and 8:45 a.m. in another.",
        quote: "the AM med-tech did not show up for work",
      },
      {
        date: "2025-07-01",
        title: "The state found a resident was given the wrong dose of medication",
        text: "Four days later the same resident was handed one tablet of another drug instead of three. A second resident noticed, and the technician gave two more. The home’s wellness director said agency technicians are always trained first. The state charged a $250 penalty.",
        quote: "R1 was supposed to receive 100mg of Lacosamide, however 150mg of Lacosamide was given.",
      },
      {
        date: "2025-09-16",
        title: "The state found a missed dose, the sixth citation under one medication rule in 2025",
        text: "An agency nurse did not give a resident a prescribed evening tablet on August 28. The five earlier citations were on February 27, April 29, May 6, July 1 and August 26.",
        quote: "A civil penalty of $1,000.00 is issued today for a repeat violation within the last 12 months",
      },
      {
        date: "2025-12-11",
        title: "The state found the home did not safeguard a resident’s belongings",
        text: "Items were gone when the resident came back after an evacuation. A company vice president said there was a major cleanup before residents returned, under the previous management company. The state also cited the home for raising the resident’s care charge without written notice.",
        quote: "discovered many items were missing that were there before",
      },
      {
        date: "2026-04-23",
        title: "The state found the home had no fixed policy on visitors",
        text: "A person who came to see two residents was not let in. The home was told to write a new policy and post it at every entrance.",
        quote: "the policy is determined by individual receptionists",
      },
    ],
  },
  clearRecord: {
    title: "What the state found at Kensington Place",
    intro: "Each dot is a day the state visited since July 2022. Two led to a citation. The state has licensed the home since October 2015.",
    visitGroups: [
      { count: 3, label: "yearly inspections" },
      { count: 4, label: "other days with a complaint visit, none substantiated" },
      { count: 9, label: "other days, two with a citation" },
    ],
    findings: [
      {
        date: "2024-12-27",
        title: "The state found a resident left the building alone",
        text: "Staff found the resident about one block away, with no signs of injury. The home reported it to the state and ran drills with all staff.",
        quote: "had wandered out of the facility unassisted",
      },
      {
        date: "2025-10-22",
        title: "The state found loose pills in a medication cart",
        text: "The nursing director secured them during the visit. The home agreed to train staff and check medications every month.",
        quote: "LPA observed pills in the medication cart that were not stored in their original container.",
      },
      {
        date: "2026-10-21",
        title: "The latest yearly inspection",
        text: "The inspector toured the home, reviewed eight resident records and five staff records, and checked medications.",
        quote: "No deficiencies are cited at this time.",
      },
    ],
  },
  homesTitle: "All nine San Mateo County homes with 50 to 99 beds",
  homesIntro: "Citations on the state’s page for each home. Burlingame Senior Living has the most, Cogir of Belmont the second most and Hopkins Manor the third most.",
  homes: [
    burlingameSeniorLiving,
    cogir,
    hopkinsManor,
    {
      name: "Oakmont of Burlingame",
      href: "/california/burlingame/oakmont-of-burlingame-601178",
      license: "415601178",
      beds: 97,
      visits: 7,
      citations: 6,
    },
    {
      name: "Peninsula Reflections",
      href: "/california/colma/peninsula-reflections-600976",
      license: "415600976",
      beds: 57,
      visits: 16,
      citations: 3,
    },
    {
      name: "The Stratford",
      href: "/california/san-mateo/stratford-the-600689",
      license: "415600689",
      beds: 96,
      visits: 9,
      citations: 3,
    },
    {
      name: "Sunrise of San Mateo",
      href: "/california/san-mateo/sunrise-of-san-mateo-600255",
      license: "415600255",
      beds: 85,
      visits: 7,
      citations: 3,
    },
    kensingtonPlace,
    {
      name: "Gordon Manor",
      href: "/california/redwood-city/gordon-manor-601115",
      license: "415601115",
      beds: 82,
      visits: 6,
      citations: 0,
    },
  ],
  othersTitle: "The homes with the most and third most citations",
  others: [
    {
      home: burlingameSeniorLiving,
      note: "A November 2024 report calls it Pacifica Senior Living Burlingame. The state’s total of 31 leaves out nine citations from the January 28, 2026 yearly inspection.",
      findings: [
        {
          date: "2024-11-15",
          title: "The state found a resident left a secured unit and staff did not know how",
          text: "The resident was seen outside the building. The home knew the resident had wandering behaviors. The report lists no injuries.",
          quote: "R1 left a secured unit unattended and the facility did not know how R1 got out.",
        },
        {
          date: "2025-07-08",
          title: "The state found both elevators had been out of service",
          text: "The interim administrator and sales manager said both were down on May 5, 2025. The state charged a $250 penalty for a repeat violation. The administrator said the van had since been fixed.",
          quote: "both elevators and the facility van were broken",
        },
      ],
    },
    {
      home: hopkinsManor,
      note: "The visits the state lists start in March 2023.",
      findings: [
        {
          date: "2024-10-18",
          title: "The state found bed bugs, and a resident treated in an emergency room for bites",
          text: "Hospital discharge notes said the bites were from bed bugs. The administrator said the home had not been fully treated. The state charged a $500 penalty.",
          quote: "the bed bug issue at the facility has been going on since March of 2024",
        },
        {
          date: "2024-12-18",
          title: "The state found a resident fell and staff did not know for four hours",
          text: "911 was not called until the resident’s family arrived, five to six hours after the fall. It happened in March 2024. The state charged a $500 penalty.",
          quote: "staff did not know R1 had fallen until four hours later",
        },
      ],
    },
  ],
  limits: [
    {
      title: "How we counted",
      text: "Visits and citations are the totals on the state’s page for each home, read on December 24, 2026. The state keeps about five years of reports there, and the newest visits may not be posted yet. Kensington Place’s list starts in July 2022 and Cogir of Belmont’s in March 2022. When the state replaces a report, it counts the citation again, so some findings can count twice.",
    },
    {
      title: "Why some homes get more visits",
      text: "The state visits every home for a yearly inspection and again for each complaint. A home with more complaints gets more visits and more chances to be cited.",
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
