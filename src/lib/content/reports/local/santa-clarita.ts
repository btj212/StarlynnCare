import type { LocalHome, LocalReport } from "./types";

const oakmontValencia: LocalHome = {
  name: "Oakmont of Valencia",
  href: "/california/valencia/oakmont-of-valencia-610183",
  license: "197610183",
  beds: 144,
  visits: 49,
  citations: 40,
};
const atria: LocalHome = {
  name: "Atria Santa Clarita",
  href: "/california/santa-clarita/atria-santa-clarita-608685",
  license: "197608685",
  beds: 160,
  visits: 39,
  citations: 19,
};
const oakmontSantaClarita: LocalHome = {
  name: "Oakmont of Santa Clarita",
  href: "/california/santa-clarita/oakmont-of-santa-clarita-610184",
  license: "197610184",
  beds: 121,
  visits: 11,
  citations: 2,
};
const sunrise: LocalHome = {
  name: "Sunrise at Sterling Canyon",
  href: "/california/valencia/sunrise-at-sterling-canyon-603807",
  license: "197603807",
  beds: 140,
  visits: 9,
  citations: 0,
};

export const SANTA_CLARITA: LocalReport = {
  slug: "santa-clarita",
  area: "Santa Clarita",
  metaTitle: "State Citations at Four Assisted Living Homes in the Santa Clarita Area | StarlynnCare",
  description:
    "State citations at all four Santa Clarita area homes with 50 or more beds. Oakmont of Valencia has 40, the most. Sunrise at Sterling Canyon has none.",
  headline: "State citations at four assisted living homes in the Santa Clarita area",
  dek: "Oakmont of Valencia has 40 citations, the most of the four homes with 50 or more beds. Sunrise at Sterling Canyon has none. Both are in Valencia. Oakmont has 144 beds and Sunrise has 140.",
  published: "2026-12-24",
  checkedLabel: "December 24, 2026",
  cited: {
    ...oakmontValencia,
    residents: 101,
    residentsOn: "2025-10-02",
    firstVisit: "2022-02-02",
    complaints: 36,
    licenseNote:
      "The state’s page lists an action to revoke this home’s license as pending, dated September 3, 2026.",
  },
  clear: {
    ...sunrise,
    residents: 122,
    residentsOn: "2026-11-07",
    firstVisit: "2022-09-14",
    complaints: 4,
  },
  sameComplaint: {
    title: "Complaints about a resident’s falls at both homes",
    intro: "Each complaint said a resident had multiple falls while in care. The state investigated both.",
    cited: {
      date: "2023-03-29",
      result: "Substantiated",
      title: "Oakmont of Valencia",
      text: "The report lists a broken nasal tip and three rib fractures. In June 2026 the state set a $10,000 penalty over the falls and fractures.",
      quote: "there were no updated reappraisals or fall plans in place",
    },
    clear: {
      date: "2022-09-14",
      result: "Not substantiated",
      title: "Sunrise at Sterling Canyon",
      text: "Nine of 12 residents interviewed said staff check on them often and they feel very safe. The person with power of attorney for the resident said the home did not cause the falls.",
      quote: "the facility staff checks them frequently (every 2 hours)",
    },
  },
  citedFindings: {
    title: "State findings at Oakmont of Valencia",
    intro:
      "These are five of the state’s reports on the home. At least two of its 40 citations repeat a finding about the same resident’s falls.",
    findings: [
      {
        date: "2025-03-27",
        title: "The state found eight residents missed their medication",
        text: "It happened on March 17, 2025. The home told families and doctors. It reported no adverse effects.",
        quote: "the disbursement of noon medication was missed and not given to residents",
      },
      {
        date: "2026-08-05",
        title: "The state found a resident died after staff gave them another resident’s medication",
        text: "Staff gave the resident five wrong medications in November 2022. The state found that no one called 911, the doctor or the family right after the error was discovered. Staff the home said were told to check on the resident denied being told. The state set a $15,000 penalty.",
        quote: "a violation that the Department determines resulted in the death of a resident",
      },
      {
        date: "2026-08-07",
        title: "The state found staff did not secure a resident who fell from a wheelchair",
        text: "The resident fell from a wheelchair in 2021 and broke both nasal bones. The state set a $10,000 penalty.",
        quote: "failing to properly secure the footrest of the wheelchair",
      },
      {
        date: "2026-09-29",
        title: "The state found a resident got seven medications meant for someone else",
        text: "It happened on September 25. The resident went to the hospital and returned the same day. The home removed two workers from their positions and held more training.",
        quote: "seven (7) medications were given to R1 intended for R2",
      },
      {
        date: "2026-10-07",
        title: "The state found a memory care resident left through an alarmed door unseen",
        text: "It happened in March 2026. Staff found the resident outside several minutes later. The state first ruled the supervision complaint not substantiated, then changed the finding after reviewing more documents.",
        quote: "R1 exited through an alarmed door unwitnessed near room #120",
      },
    ],
  },
  clearRecord: {
    title: "State findings at Sunrise at Sterling Canyon",
    intro:
      "Each dot is a day the state visited since September 2022. None led to a citation. The state has licensed the home since 2002.",
    visitGroups: [
      { count: 4, label: "yearly inspections" },
      { count: 4, label: "other days with a complaint visit, none substantiated" },
      { count: 1, label: "other day" },
    ],
    findings: [
      {
        date: "2026-11-07",
        title: "The latest yearly inspection",
        text: "The inspector checked 10 resident rooms chosen at random, the kitchen, bathrooms, fire safety equipment and medication storage.",
        quote: "No health and safety hazards noted during the visit.",
      },
    ],
  },
  homesTitle: "All four Santa Clarita area homes with 50 or more beds",
  homesIntro: "Citations on the state’s page for each home. Oakmont of Valencia has the most.",
  homes: [oakmontValencia, atria, oakmontSantaClarita, sunrise],
  othersTitle: "Home with the second most citations",
  others: [
    {
      home: atria,
      note: "Licensed since February 2015.",
      findings: [
        {
          date: "2026-07-16",
          title: "The state found staff neglect led to a resident’s broken thigh bone",
          text: "The resident had six falls between September and December 2024. The state charged a $500 penalty. The home said the person responsible for the resident was unavailable for the meeting to update the care plan. This report amends one from October 2025.",
          quote: "contributed to the circumstances that resulted in R1 sustaining a fractured femur",
        },
        {
          date: "2026-09-29",
          title: "The state found a resident who needs help to go out was outside alone",
          text: "Staff found the resident and brought them back. The report says other residents had also been found outside without the help they need. The home gave the inspector its staff training records.",
          quote: "R1 was found outside the facility walking on the sidewalk",
        },
        {
          date: "2026-11-04",
          title: "The state found a lack of supervision led to a resident’s broken hip",
          text: "Another resident pushed them on or about August 14, 2026. Staff called 911. The hip needed surgery. The state charged a $500 penalty.",
          quote: "the facility failed to ensure adequate supervision to prevent the incident",
        },
      ],
    },
  ],
  limits: [
    {
      title: "How we counted",
      text: "Visits and citations are the totals on the state’s page for each home, read on December 24, 2026. The state keeps about five years of reports there, and the newest visits may not be posted yet, so “none” means none in the visits listed now. Sunrise’s list starts in September 2022 and Oakmont of Valencia’s in February 2022. When the state replaces a report, it counts the citation again. Two complaints about the same event can also each lead to a citation. Some findings count twice.",
    },
    {
      title: "Why some homes get more visits",
      text: "The state visits every home for a yearly inspection and again for each complaint. A home with more complaints gets more visits and more chances to be cited. Oakmont of Valencia had 36 complaints and Sunrise had four.",
    },
    {
      title: "What the terms mean",
      text: "A citation is a licensing inspector’s finding. Homes can appeal. “Not substantiated” means the state did not have enough evidence to prove the complaint. It does not mean the event did not happen. In the quotes, R1, R2 and so on are residents.",
    },
    {
      title: "Responses from the homes",
      text: "The homes’ responses on this page come from the state reports. We have not asked the homes for comment. The state’s page lists an action to revoke Oakmont of Valencia’s license as pending, dated September 3, 2026. Pending means there is no final decision. The state’s pages show no license action pending against the other three homes.",
    },
  ],
};
