import type { LocalHome, LocalReport } from "./types";

const vistas: LocalHome = {
  name: "The Vistas at Oxnard Senior Living",
  href: "/california/oxnard/vistas-at-oxnard-senior-living-the-802425",
  license: "565802425",
  beds: 100,
  visits: 65,
  citations: 79,
};
const lexington: LocalHome = {
  name: "Lexington Assisted Living",
  href: "/california/ventura/lexington-assisted-living-850111",
  license: "565850111",
  beds: 125,
  visits: 38,
  citations: 43,
};
const oakmontSimi: LocalHome = {
  name: "Oakmont of Simi Valley",
  href: "/california/simi-valley/oakmont-of-simi-valley-850291",
  license: "565850291",
  beds: 121,
  visits: 10,
  citations: 0,
};

export const VENTURA_COUNTY: LocalReport = {
  slug: "ventura-county",
  area: "Ventura County",
  metaTitle: "State Citations at 11 Assisted Living Homes in Ventura County | StarlynnCare",
  description:
    "State citations at the 11 Ventura County assisted living homes with 100 to 125 beds. The Vistas at Oxnard has 79, the most. Oakmont of Simi Valley has none.",
  headline: "State citations at 11 assisted living homes in Ventura County",
  dek: "The Vistas at Oxnard has 79 citations, the most of the 11 homes with 100 to 125 beds. Oakmont of Simi Valley has none. The Vistas has 100 beds and Oakmont has 121.",
  published: "2026-12-24",
  checkedLabel: "December 24, 2026",
  cited: {
    ...vistas,
    residents: 45,
    residentsOn: "2026-04-08",
    firstVisit: "2021-12-13",
    complaints: 41,
    licenseNote:
      "The state revoked this home’s license, put the revocation on hold and placed the home on probation from February 27, 2024, to February 26, 2027.",
  },
  clear: {
    ...oakmontSimi,
    residents: 82,
    residentsOn: "2026-01-26",
    firstVisit: "2022-11-30",
    complaints: 2,
  },
  sameComplaint: {
    title: "Complaints about food service at both homes",
    intro: "The state investigated both complaints with unannounced visits.",
    cited: {
      date: "2024-06-27",
      result: "Substantiated",
      title: "The Vistas at Oxnard",
      text: "The complaint dates from July 2022. Staff and residents said meals came late or not at all during COVID outbreaks, and that the home ran out of basic food. The home was then called Pacifica Senior Living Oxnard.",
      quote: "The food would get to many of the rooms cold.",
    },
    clear: {
      date: "2025-04-14",
      result: "Not substantiated",
      title: "Oakmont of Simi Valley",
      text: "All eight staff interviewed said food reaches memory care on time. Three family members had no concerns. The inspector found the main kitchen well stocked.",
      quote: "All food was properly stored.",
    },
  },
  citedFindings: {
    title: "State findings at The Vistas",
    intro:
      "These are six of the state’s reports on the home. The state cited five findings about one resident twice, in two reports a week apart in March 2022. The state’s page says a new management company took over on October 1, 2025.",
    findings: [
      {
        date: "2025-12-29",
        title: "The state found staff drank alcohol while working",
        text: "Twelve days earlier the state had found that staff slept on shift but had not substantiated the drinking. The director later received photos. The home reported them to the state and fired three workers.",
        quote: "the ED received pictures of three (3) staff members consuming alcohol and sleeping while working",
      },
      {
        date: "2026-05-18",
        title: "The state found three residents did not get medication as prescribed",
        text: "Two residents missed doses. One was given a medication for two months after a doctor said to stop it. The director confirmed the allegation. The home retrained staff and changed pharmacies. The state charged a $250 penalty.",
        quote: "the medication was documented as administered on the days in between",
      },
      {
        date: "2026-10-01",
        title: "The state found a memory care resident left when a door alarm was not on",
        text: "It happened on September 13. Staff found the resident at a neighboring building. The home reported it to the state and retrained staff.",
        quote: "alarm did not sound when R1 exited the secured MC unit",
      },
      {
        date: "2026-10-29",
        title: "The state found medications in memory care were not given as prescribed",
        text: "The inspector reviewed records for seven residents and found errors. The director said audits had found errors and staff got more training. The state charged a $250 penalty.",
        quote: "no disciplinary action or changes to existing procedures had been implemented after these reports",
      },
      {
        date: "2026-11-18",
        title: "The state found the home did not do the monthly audits its probation requires",
        text: "The state also cited the home for staff training that did not meet the probation terms. The home agreed to keep the audits up to date.",
        quote: "the monthly quality assurance audit reports were not available to the Department for review",
      },
      {
        date: "2026-12-17",
        title: "The state found the home admitted a resident with a wound without state approval",
        text: "Its probation requires approval first. The home said no wound was disclosed before the resident moved in. The state charged a $1,000 penalty for a repeat violation. It had cited the home for two other residents with wounds on November 18.",
        quote: "The facility did not obtain an approval for R1's health condition",
      },
    ],
  },
  clearRecord: {
    title: "State findings at Oakmont of Simi Valley",
    intro:
      "Each dot is a day the state visited since November 2022. None led to a citation. The state has licensed the home since January 2023.",
    visitGroups: [
      { count: 3, label: "yearly inspections" },
      { count: 2, label: "other days with a complaint visit, none substantiated" },
      { count: 5, label: "other days, three of them about incident reports" },
    ],
    findings: [
      {
        date: "2026-01-26",
        title: "The latest yearly inspection",
        text: "Inspectors toured the home and checked the kitchen, medication storage, and seven resident and seven staff files.",
        quote: "No deficiencies were observed during medication review.",
      },
      {
        date: "2026-10-02",
        title: "The state reviewed three incident reports about staff conduct",
        text: "The reports from July 2025, January 2026 and May 2026 said staff had slapped, handled roughly or inappropriately touched residents. Two residents were involved. The workers named in two of the reports denied it. The state issued no citation.",
        quote: "no further investigation is required for the incidents listed above",
      },
    ],
  },
  homesTitle: "All 11 Ventura County homes with 100 to 125 beds",
  homesIntro: "Citations on the state’s page for each home. The Vistas has the most and Lexington the second most. Homes with fewer than 100 or more than 125 beds are not in this chart.",
  homes: [
    vistas,
    lexington,
    { name: "Varenita of Westlake", license: "565850150", beds: 115, visits: 18, citations: 15 },
    {
      name: "Varenita of Simi Valley",
      href: "/california/simi-valley/varenita-of-simi-valley-610007",
      license: "567610007",
      beds: 110,
      visits: 24,
      citations: 15,
    },
    { name: "The Gables of Ojai", license: "565800551", beds: 118, visits: 17, citations: 13 },
    {
      name: "Laurel Heights",
      href: "/california/moorpark/laurel-heights-850243",
      license: "565850243",
      beds: 112,
      visits: 18,
      citations: 11,
    },
    {
      name: "Aegis Living Ventura",
      href: "/california/ventura/aegis-living-ventura-850141",
      license: "565850141",
      beds: 100,
      visits: 17,
      citations: 11,
    },
    {
      name: "Ivy Park at Wood Ranch",
      href: "/california/simi-valley/ivy-park-at-wood-ranch-850424",
      license: "565850424",
      beds: 100,
      visits: 12,
      citations: 10,
    },
    {
      name: "AlmaVia of Camarillo",
      href: "/california/camarillo/almavia-of-camarillo-800682",
      license: "565800682",
      beds: 100,
      visits: 15,
      citations: 8,
    },
    { name: "The Palms at Bonaventure", license: "565850615", beds: 121, visits: 6, citations: 3 },
    oakmontSimi,
  ],
  othersTitle: "Home with the second most citations",
  others: [
    {
      home: lexington,
      note: "Licensed since November 2020.",
      findings: [
        {
          date: "2025-01-21",
          title: "The state found a resident had a seizure after missing seizure medication",
          text: "The resident went to the hospital in August 2024 and later died. The state did not substantiate that the home caused the death. The resident’s neurosurgeon said it was not due to the missed medication. The state charged a $1,000 penalty.",
          quote: "the missed dosages of R1’s seizure medication during the 10-day stay at the facility, more than likely caused the seizure",
        },
        {
          date: "2026-07-28",
          title: "The state found the home kept a resident with a stage 3 wound without state approval",
          text: "It was for six weeks in 2025. The state did not substantiate that neglect caused the wound. A wound specialist said it was not a pressure sore. The home’s clinical director said they did not know the wound was one the rules prohibit.",
          quote: "the facility did not request nor obtain an exception to retain R1 with the prohibited health condition",
        },
      ],
    },
  ],
  limits: [
    {
      title: "How we counted",
      text: "Visits and citations are the totals on the state’s page for each home, read on December 24, 2026. The state keeps about five years of reports there, and the newest visits may not be posted yet, so “none” means none in the visits listed now. Oakmont’s list starts in November 2022 and The Vistas’ in December 2021. When the state replaces a report, it counts the citation again. Two complaints about the same event can also each lead to a citation. Some findings count twice.",
    },
    {
      title: "Why some homes get more visits",
      text: "The state visits every home for a yearly inspection and again for each complaint. A home with more complaints gets more visits and more chances to be cited. The Vistas had 41 complaints and Oakmont had two. The state also makes extra visits to a home on probation.",
    },
    {
      title: "What the terms mean",
      text: "A citation is a licensing inspector’s finding. Homes can appeal. “Not substantiated” means the state did not have enough evidence to prove the complaint. It does not mean the event did not happen. In the quotes, R1, R2 and so on are residents.",
    },
    {
      title: "Responses from the homes",
      text: "The homes’ responses on this page come from the state reports. We have not asked the homes for comment. The Vistas is on probation until February 26, 2027. The state’s pages show no new license action pending against any of the 11 homes.",
    },
  ],
};
