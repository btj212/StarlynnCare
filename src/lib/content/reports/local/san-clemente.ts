import type { LocalHome, LocalReport } from "./types";

const sc = (slug: string) => `/california/san-clemente/${slug}`;
const sjc = (slug: string) => `/california/san-juan-capistrano/${slug}`;

const villas: LocalHome = {
  name: "San Clemente Villas by the Sea",
  href: sc("san-clemente-villas-by-the-sea-6472"),
  license: "306006472",
  beds: 190,
  visits: 17,
  citations: 11,
};
const rayas: LocalHome = {
  name: "Raya’s Paradise of San Clemente",
  href: sc("raya-s-paradise-of-san-clemente-6014"),
  license: "306006014",
  beds: 80,
  visits: 29,
  citations: 23,
};
const seville: LocalHome = {
  name: "The Seville of San Clemente",
  href: sc("seville-of-san-clemente-the-6584"),
  license: "306006584",
  beds: 130,
  visits: 13,
  citations: 20,
};
const atria: LocalHome = {
  name: "Atria San Juan",
  href: sjc("atria-san-juan-347"),
  license: "306000347",
  beds: 140,
  visits: 9,
  citations: 0,
};

export const SAN_CLEMENTE: LocalReport = {
  slug: "san-clemente",
  area: "San Clemente and San Juan Capistrano",
  metaTitle: "State Citations at Eight Assisted Living Homes in the San Clemente Area | StarlynnCare",
  description:
    "State citations at all eight assisted living homes with 50 or more beds in San Clemente and San Juan Capistrano. The Seville has 20. Atria San Juan has none.",
  headline: "State citations at eight assisted living homes in San Clemente and San Juan Capistrano",
  dek: "The Seville of San Clemente has 20 citations, the second most of the eight homes with 50 or more beds. Raya’s Paradise has the most, with 23. Atria San Juan has none. The Seville has 130 beds and Atria San Juan has 140.",
  published: "2026-12-24",
  checkedLabel: "December 29, 2026",
  cited: {
    ...seville,
    residents: 77,
    residentsOn: "2026-08-06",
    firstVisit: "2024-08-09",
    complaints: 8,
  },
  clear: {
    ...atria,
    residents: 98,
    residentsOn: "2026-05-12",
    firstVisit: "2022-05-03",
    complaints: 5,
  },
  sameComplaint: {
    title: "Complaints about medication at both homes",
    intro: "The state reviewed one resident’s records at each home.",
    cited: {
      date: "2025-08-07",
      result: "Cited",
      title: "The Seville of San Clemente",
      text: "Staff also gave the resident double the dose of a second medication on May 16, 2025. A nurse saw no adverse reaction to the May 2 error. The resident later died at a hospital. The death certificate did not list a medication error as a cause, and a complaint about the death was not substantiated.",
      quote: "a medication error occurred on May 2, 2025, in which R1 received triple her prescribed dosage",
    },
    clear: {
      date: "2023-09-21",
      result: "Not substantiated",
      title: "Atria San Juan",
      text: "The complaint said staff did not give medication as prescribed. The inspector checked the resident’s medication records and interviewed staff, the resident and the resident’s representative.",
      quote: "R1 reported that they have received all their medication as prescribed.",
    },
  },
  citedFindings: {
    title: "State findings at The Seville",
    intro: "These are six more of the state reports that cite the home.",
    findings: [
      {
        date: "2025-08-19",
        title: "The state found two residents did not get medications as prescribed",
        text: "The records were from February 2025. The state also found 31 prescription medications in the apartment of a resident whose medications staff were supposed to manage. A complaint about incomplete resident files was unfounded.",
        quote: "two out of seven residents' medications were not given as prescribed",
      },
      {
        date: "2026-03-18",
        title: "The state found a resident was left outside in the early morning",
        text: "A staff member saw the resident on the front patio in pajamas at about 6:05 a.m. on January 13, 2026.",
        quote: "It has not been determined how long the resident was outside.",
      },
      {
        date: "2026-07-03",
        title: "The state found medication errors with three residents",
        text: "The home reported them. Staff forgot one resident’s medications, gave another a spouse’s nasal spray, and missed about a week of doses for a third. The report says none had after effects. One staff member was retrained and another was fired.",
        quote: "due to medication not being checked in on time upon delivery to the facility",
      },
      {
        date: "2026-08-06",
        title: "The state found five of seven staff files lacked proof of yearly training",
        text: "This was the latest yearly inspection. The report says the home appeared clean and safe, and that medications appeared to be given as ordered.",
        quote: "five out of seven staff files did not contain proof of required annual training",
      },
      {
        date: "2026-10-01",
        title: "The state found too few staff to answer call buttons on time",
        text: "Two caregivers said staffing had improved but was still a struggle at times. Seven other allegations in the complaint were not substantiated or unfounded. The state had also cited the home for slow answers in August 2025.",
        quote: "observed six response times between 24 minutes and 55 minutes",
      },
      {
        date: "2026-10-09",
        title: "The state found a staff member slapped a resident",
        text: "It happened on September 19, 2026. The report calls it light and says the resident had kicked the staff member. The resident had no injuries.",
        quote: "S1 acknowledged the incident and was terminated effective 10/01/2026.",
      },
    ],
  },
  clearRecord: {
    title: "State findings at Atria San Juan",
    intro: "Each dot is a day the state visited since May 2022. None led to a citation. The state has licensed the home since 1996.",
    visitGroups: [
      { count: 4, label: "yearly inspections" },
      { count: 5, label: "other days with a complaint visit, none substantiated" },
    ],
    findings: [
      {
        date: "2026-05-12",
        title: "The latest yearly inspection",
        text: "The inspector checked rooms, the kitchen, memory care exit doors, seven staff files, and ten residents’ records and medications.",
        quote: "No deficiencies are being cited as a result of this visit.",
      },
    ],
  },
  homesTitle: "All eight San Clemente and San Juan Capistrano homes with 50 or more beds",
  homesIntro: "Citations on the state’s page for each home. Raya’s Paradise has the most, with 23, and The Seville the second most, with 20. Serra Sol is third and San Clemente Villas fourth. Atria San Juan has none. We compared The Seville with Atria San Juan because they have a similar number of beds.",
  homes: [
    rayas,
    seville,
    { name: "Serra Sol", href: sjc("serra-sol-5946"), license: "306005946", beds: 70, visits: 25, citations: 12 },
    villas,
    {
      name: "Silverado San Juan Capistrano",
      href: sjc("silverado-senior-living-san-juan-capistrano-5691"),
      license: "306005691",
      beds: 96,
      visits: 13,
      citations: 8,
    },
    {
      name: "Capistrano Senior Living",
      href: sjc("capistrano-senior-living-5949"),
      license: "306005949",
      beds: 125,
      visits: 12,
      citations: 5,
    },
    { name: "Ivy Park at San Juan Capistrano", license: "306006203", beds: 120, visits: 13, citations: 1 },
    atria,
  ],
  othersTitle: "State findings at Raya’s Paradise and San Clemente Villas",
  others: [
    {
      home: rayas,
      note: "Licensed since July 2022.",
      findings: [
        {
          date: "2026-04-21",
          title: "The state found a resident had an unexplained broken leg",
          text: "An X-ray on June 6, 2025 showed the break. The state said a penalty was being decided. Two other allegations, about telling the family and getting timely medical care, were not substantiated.",
          quote: "Facility staff denied any falls had occurred.",
        },
        {
          date: "2026-12-03",
          title: "The state found neglect after a resident who had fallen broke a hip",
          text: "Staff found the resident on the floor on July 8, 2026. The home’s nurse said the care plan had changed to checks every two hours after the falls. The state also cited the home for not reporting falls and for turning family visitors away at first.",
          quote: "The Department did not observe any re-assessments provided to the resident after each fall",
        },
      ],
    },
    {
      home: villas,
      note: "Its current license began in August 2024.",
      findings: [
        {
          date: "2026-04-01",
          title: "The state found a resident left the home unsupervised twice in a week",
          text: "The dates were March 18 and March 24, 2026. The resident’s doctor had said they could not leave alone. The home then gave them a companion. The state charged a penalty.",
          quote: "was returned to the facility by a bystander who observed the resident outside the facility",
        },
        {
          date: "2026-04-09",
          title: "The state found staff gave a resident another resident’s medications",
          text: "The home reported the error itself on September 4, 2024 and gave the staff member a written warning. The resident was in the hospital until September 8. The home’s notes say the hospital reported no adverse effects.",
          quote: "received three medications belonging to another resident and was hospitalized for observation",
        },
        {
          date: "2026-07-09",
          title: "The state found a resident left memory care without staff knowing",
          text: "An off-duty caregiver found the resident in a grocery store parking lot about 0.2 miles away in May 2026 and brought them back. The home then trained its staff. The state charged a penalty.",
          quote: "Staff were unaware the resident had eloped out of the memory care unit.",
        },
        {
          date: "2026-08-27",
          title: "The state found six of six staff files lacked required training",
          text: "The state cited the home for yearly training and for CPR training. It had also cited the home for training at the August 2025 inspection.",
          quote: "the licensee did not comply with the section cited above in six out of six staff",
        },
      ],
    },
  ],
  limits: [
    {
      title: "How we counted",
      text: "Visits and citations are the totals on the state’s page for each home, read on December 29, 2026. The state keeps about five years of reports there, and the newest visits may not be posted yet, so “none” means none in the visits listed now. Atria’s list starts in May 2022. The Seville’s starts in August 2024, when its current license began. Since then the state lists 13 visits to The Seville and five to Atria. When the state replaces a report, it counts the citation again, so some findings can count twice.",
    },
    {
      title: "Why some homes get more visits",
      text: "The state visits every home for a yearly inspection and again for each complaint. A home with more complaints gets more visits and more chances to be cited.",
    },
    {
      title: "What the terms mean",
      text: "A citation is a licensing inspector’s finding. Homes can appeal. “Not substantiated” means the state did not have enough evidence to prove the complaint. It does not mean the event did not happen. “Unfounded” means the state found the complaint was false or had no reasonable basis. In the quotes, R1, R2 and so on are residents and S1, S2 and so on are staff members.",
    },
    {
      title: "Responses from the homes",
      text: "The homes’ responses on this page come from the state reports. We have not asked the homes for comment. The state’s pages show no license action pending against any of the eight homes.",
    },
  ],
};
