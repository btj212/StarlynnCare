import type { LocalHome, LocalReport } from "./types";

const page = (slug: string) => `/california/oakland/${slug}`;

const oaklandHeights: LocalHome = {
  name: "Oakland Heights Senior Living",
  href: page("oakland-heights-senior-living-200513"),
  license: "019200513",
  beds: 197,
  visits: 60,
  citations: 45,
};
const lakePark: LocalHome = {
  name: "Lake Park Senior Living",
  license: "019201182",
  beds: 275,
  visits: 47,
  citations: 23,
};
const pointAtRockridge: LocalHome = {
  name: "The Point at Rockridge",
  href: page("point-at-rockridge-the-200873"),
  license: "019200873",
  beds: 186,
  visits: 41,
  citations: 20,
};
const merrillGardens: LocalHome = {
  name: "Merrill Gardens at Rockridge",
  href: page("merrill-gardens-at-rockridge-200879"),
  license: "019200879",
  beds: 150,
  visits: 24,
  citations: 11,
};

export const OAKLAND: LocalReport = {
  slug: "oakland",
  area: "Oakland",
  metaTitle: "Oakland Assisted Living Inspections Compared | StarlynnCare",
  description:
    "State citations at all 10 Oakland assisted living homes with 50 or more beds. 45 citations at one home, 11 at another with the same type of license.",
  headline: [
    "Two Oakland homes, one state office.",
    "One has 45 state citations.",
    "The other has 11.",
  ],
  dek: "Oakland Heights Senior Living and Merrill Gardens at Rockridge hold the same type of state license, and the state’s Oakland office inspects both. Each has more than 100 residents. The state’s list of visits starts in December 2021 at one and February 2022 at the other.",
  published: "2026-12-24",
  checkedLabel: "December 24, 2026",
  cited: {
    ...oaklandHeights,
    residents: 107,
    residentsOn: "2026-07-10",
    firstVisit: "2021-12-06",
    complaints: 51,
  },
  clear: {
    ...merrillGardens,
    residents: 128,
    residentsOn: "2026-09-17",
    firstVisit: "2022-02-02",
    complaints: 13,
  },
  citedFindings: {
    title: "What the state found at Oakland Heights",
    intro: "Six of the reports behind the 45 citations. State reports from before 2025 use the home’s earlier name, Pacifica Senior Living Oakland.",
    findings: [
      {
        date: "2023-02-24",
        title: "The state found staff did not answer a resident’s calls in a timely manner",
        text: "The state reviewed call button records after a complaint from 2021. One resident told the state that staff came within 10 to 15 minutes. Another said 30 minutes at most.",
        quote: "ranging from 16 minutes 57 seconds to 65 minutes to 59 seconds",
      },
      {
        date: "2025-11-24",
        title: "The state found the home charged a resident for bed bug treatment",
        text: "The home had the resident sign an addendum to pay for treatment or face eviction. The resident paid $3,275 in June 2025. The state told the home to repay residents.",
        quote: "This cost cannot be transferred to the residents in care.",
      },
      {
        date: "2026-04-28",
        title: "The state found a resident’s emergency pendant did not work when they fell",
        text: "Another resident alerted staff. Staff said the resident had been told how to check the battery and never reported a low one.",
        quote: "it is still the responsibility of staff to monitor the pendent and ensure it is in working condition",
      },
      {
        date: "2026-08-06",
        title: "The state found medications within reach of two residents who were not able to manage them",
        text: "The same report cites unlocked knives and cleaning supplies, a live roach in a dining area cabinet, and floors that were not clean. The state cited nine violations and charged a $250 penalty for a repeat violation.",
        quote: "medications that are required to be centrally stored accessible to residents R7, and R8",
      },
      {
        date: "2026-08-12",
        title: "The state found the home did not report two residents who got lost and walked on a freeway shoulder",
        text: "It happened on July 25. The residents returned with no reported injuries. A staff member told the state that both are allowed to leave on their own.",
        quote: "became lost, and were observed walking along the shoulder of the freeway",
      },
      {
        date: "2026-09-05",
        title: "The state found an eviction notice left out facts the law requires",
        text: "The home gave a resident a 30-day notice for violating its general policies. On September 8, the director told the state the home would no longer evict the resident. A complaint that the eviction was retaliation was not substantiated.",
        quote: "did not provide specific facts, including exact dates, places, witnesses, and circumstances",
      },
    ],
  },
  clearRecord: {
    title: "What the state found at Merrill Gardens",
    intro: "Each dot is a day the state visited since February 2022. The 11 citations are from four of those days, between July 2022 and February 2023.",
    visitGroups: [
      { count: 5, label: "inspections, no citations" },
      { count: 10, label: "other days with a complaint visit, citations on three of them" },
      { count: 9, label: "other days, a citation on one of them" },
    ],
    findings: [
      {
        date: "2022-08-10",
        title: "The state found staff gave a resident another resident’s medication",
        text: "The home reported the error. The resident felt fine but went to a hospital to be checked. The discharge paper listed low blood pressure due to drugs. The resident later told the state they had no symptoms. The state did not charge a penalty.",
        quote: "was given wrong medication Levothyroxine 100mg x1 tablet which belonged to resident R2",
      },
      {
        date: "2022-12-13",
        title: "The state found one care worker on the evening shift on eight days in July 2022",
        text: "The schedule called for two. The state also cited care plans from 2019 and staff who worked with residents with and without Covid-19. Complaints about food, training and paid services were not substantiated.",
        quote: "only one care staff worked at PM shift 8 days in July",
      },
      {
        date: "2023-02-01",
        title: "The state found a caregiver hit a resident",
        text: "The home reported it to the state. The police were called. The home took the caregiver off the schedule and then fired them.",
        quote: "a neighbor recorded a video that the caregiver hit resident's lower body while providing care",
      },
      {
        date: "2026-01-14",
        title: "The latest yearly inspection",
        text: "The inspector toured the home and checked food, medication storage, and five resident and six staff files.",
        quote: "No deficiencies observed or cited during this visit.",
      },
    ],
  },
  homesTitle: "All 10 Oakland homes with 50 or more beds",
  homesIntro: "Citations on the state’s page for each home. Oakland Heights has the most, Lake Park the second most, The Point at Rockridge the third most and Merrill Gardens the fourth most. We compared Oakland Heights with Merrill Gardens because they hold the same type of license and both have more than 100 residents. The Point is closer in beds, with 186. What the state found there is below. The larger homes with few or no citations, Piedmont Gardens and St. Paul’s Towers, are continuing care communities.",
  homes: [
    oaklandHeights,
    lakePark,
    pointAtRockridge,
    merrillGardens,
    {
      name: "Elder Ashram",
      href: page("elder-ashram-200956"),
      license: "019200956",
      beds: 90,
      visits: 27,
      citations: 7,
    },
    {
      name: "Mercy Retirement & Care Center",
      href: page("mercy-retirement-care-center-600255"),
      license: "015600255",
      beds: 160,
      visits: 24,
      citations: 5,
    },
    {
      name: "St. Paul’s Towers",
      href: page("st-paul-s-towers-400627"),
      license: "011400627",
      beds: 320,
      visits: 18,
      citations: 3,
    },
    {
      name: "Ivy Park at Oakland Hills",
      href: page("ivy-park-at-oakland-hills-201329"),
      license: "019201329",
      beds: 100,
      visits: 13,
      citations: 1,
    },
    {
      name: "Piedmont Gardens",
      href: page("piedmont-gardens-1-400514"),
      license: "011400514",
      beds: 321,
      visits: 18,
      citations: 0,
    },
    {
      name: "Bellaken Garden",
      href: page("bellaken-garden-600413"),
      license: "015600413",
      beds: 58,
      visits: 7,
      citations: 0,
    },
  ],
  othersTitle: "The homes with the second and third most citations",
  others: [
    {
      home: lakePark,
      note: "Its current license began in December 2022.",
      findings: [
        {
          date: "2024-12-04",
          title: "The state found too few staff at night",
          text: "Some residents need two people to move them. The state also cited the home for staff who were missing required training.",
          quote: "1 caregiver and 1 medication technician on staff during NOC shift",
        },
        {
          date: "2026-09-30",
          title: "The state found residents got medications late",
          text: "One resident said a dose came up to 3 hours late. Two others said they waited days for refills. A staff member confirmed late doses and said several medication staff had left or were on leave.",
          quote: "some residents are not getting their medications at the prescribed times",
        },
        {
          date: "2026-10-23",
          title: "The state found the home ran out of a resident’s medication",
          text: "The resident got a morning dose at noon on October 21. Staff picked up the refill that day.",
          quote: "the facility had run out of R1’s medication that morning",
        },
      ],
    },
    {
      home: pointAtRockridge,
      note: "Its current license began in August 2019.",
      findings: [
        {
          date: "2026-05-29",
          title: "The state found staff did not call 911 right away for an unresponsive resident",
          text: "A staff member said they found the resident at 9:30 AM. The fire department was notified at about 10:21 AM. The resident died. The coroner’s office said earlier help would not have changed the cause of death. A complaint that neglect caused the death was not substantiated.",
          quote: "providing or seeking medical attention sooner would not have made a difference in the cause of R1’s death",
        },
        {
          date: "2026-05-29",
          title: "The state found a memory care resident walked out the front door",
          text: "The family used a tracking device to find the resident. A physician found no health or physical issues.",
          quote: "held the door open for R1 thinking that R1 was not a memory care resident",
        },
      ],
    },
  ],
  limits: [
    {
      title: "How we counted",
      text: "Visits and citations are the totals on the state’s page for each home, read on December 24, 2026. The state keeps about five years of reports there, and the newest visits may not be posted yet, so “none” means none in the visits listed now. The Oakland Heights list starts in December 2021 and the Merrill Gardens list in February 2022. Each count covers a home’s current license only. The license for Ivy Park at Oakland Hills began in October 2024. When the state replaces a report, it counts the citation again, so some findings can count twice.",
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
      text: "The homes’ responses on this page come from the state reports. We have not asked the homes for comment. The state’s pages show no license action pending against any of the 10 homes.",
    },
  ],
};
