import type { LocalHome, LocalReport } from "./types";

const page = (slug: string) => `/california/chula-vista/${slug}`;

const bonitaVilla: LocalHome = {
  name: "Bonita Villa Senior Living",
  href: page("bonita-villa-senior-living-604544"),
  license: "374604544",
  beds: 145,
  visits: 73,
  citations: 61,
};
const otayRanch: LocalHome = {
  name: "Ivy Park at Otay Ranch",
  href: page("ivy-park-at-otay-ranch-604455"),
  license: "374604455",
  beds: 137,
  visits: 40,
  citations: 22,
};
const westmont: LocalHome = {
  name: "Westmont at San Miguel Ranch",
  href: page("westmont-at-san-miguel-ranch-603509"),
  license: "374603509",
  beds: 105,
  visits: 31,
  citations: 15,
};
const ivyBonita: LocalHome = {
  name: "Ivy Park at Bonita",
  href: page("ivy-park-at-bonita-604757"),
  license: "374604757",
  beds: 96,
  visits: 10,
  citations: 3,
};

export const CHULA_VISTA: LocalReport = {
  slug: "chula-vista",
  area: "Chula Vista",
  metaTitle: "State Citations at Eight Assisted Living Homes in Chula Vista | StarlynnCare",
  description:
    "State citations at all eight Chula Vista assisted living homes with 50 or more beds. Bonita Villa has 61, the most. Ivy Park at Otay Ranch has 22.",
  headline: "State citations at eight assisted living homes in Chula Vista",
  dek: "Bonita Villa Senior Living has 61 citations, the most of the eight homes with 50 or more beds. Ivy Park at Otay Ranch, which is close to it in size, has 22. The state’s list of visits to each home starts in April 2022.",
  published: "2026-12-24",
  checkedLabel: "December 24, 2026",
  cited: {
    ...bonitaVilla,
    residents: 78,
    residentsOn: "2026-10-20",
    firstVisit: "2022-04-22",
    complaints: 42,
  },
  clear: {
    ...otayRanch,
    residents: 113,
    residentsOn: "2026-10-23",
    firstVisit: "2022-04-11",
    complaints: 20,
  },
  citedFindings: {
    title: "State findings at Bonita Villa",
    intro: "These are six of the state reports that cite the home. The yearly inspection on January 27, 2026 found no deficiencies.",
    findings: [
      {
        date: "2025-12-23",
        title: "The state found lack of care contributed to a resident’s death",
        text: "The report uses the home’s former name, Pacifica Senior Living Bonita. Its records show 10 falls in about six months. The last was in May 2024 and broke the resident’s hip. They died on June 1, 2024. The executive director said they did not know of any falls. The state charged a $500 penalty and said an additional one was under review.",
        quote: "The facility did not address the falls and implement fall mitigation measures",
      },
      {
        date: "2026-03-27",
        title: "The state found the home refused to take a resident back from the hospital",
        text: "The state substantiated complaints of abandonment and unlawful eviction. The home said the resident now needed more care than it could give. Hospital staff said no medical orders showed that.",
        quote: "R1 was medically cleared to return",
      },
      {
        date: "2026-04-27",
        title: "The state found a resident who hit their head did not get timely care",
        text: "The resident fell on October 20, 2025. Staff called 911 on October 22. The state found no record of hourly checks in between. One staff member said the resident refused medical care. The resident said they did not refuse.",
        quote: "R1 stated they remained in their room for two days in pain",
      },
      {
        date: "2026-08-04",
        title: "The state found bedridden residents in a home not cleared for them",
        text: "Three of 81 residents were bedridden. The state had cited the home for the same thing on April 15, 2026. It charged a $1,000 penalty for the repeat.",
        quote: "The facility does not have a fire clearance that allows for bedridden residents.",
      },
      {
        date: "2026-09-01",
        title: "The state found one person was on duty overnight when a resident fell",
        text: "The resident pressed an emergency pendant and stayed on the floor for several hours. The staff member was assigned to the memory care unit. An outside responder told the state the resident did not show signs of serious injury.",
        quote: "The building had only one staff member on duty overnight",
      },
      {
        date: "2026-10-20",
        title: "The state found staff did not answer call buttons on time",
        text: "One resident said staff did not respond, so they called 911. A second complaint in the same report, about belongings, was not substantiated.",
        quote: "staff did not consistently respond to call buttons in a timely manner",
      },
    ],
  },
  clearRecord: {
    title: "State findings at Ivy Park at Otay Ranch",
    intro: "Each dot is a day the state visited since April 2022. The home has 22 citations, the second most in Chula Vista.",
    visitGroups: [
      { count: 4, label: "yearly inspections, no citations" },
      { count: 21, label: "other days with a complaint visit, citations on 11 of them" },
      { count: 15, label: "other days, citations on two of them" },
    ],
    findings: [
      {
        date: "2025-05-14",
        title: "The state found two residents left the home without supervision",
        text: "One left memory care in March 2025 during a staff drill and was found on the sidewalk minutes later. The other walked to an intersection. The director said that resident’s doctor allowed them to go out alone. No injuries were reported.",
        quote: "care staff did not accurately count the residents and failed to alert that R1 was missing",
      },
      {
        date: "2025-09-11",
        title: "The state found a new resident left the home without supervision",
        text: "It was September 2, 2025. A neighbor called the home. A staff member said it was the resident’s second day there and that they were gone about two hours. The home reported no visible injuries. Staff had cleared the exit alarm.",
        quote: "without realizing that a resident had exited the facility",
      },
      {
        date: "2026-06-16",
        title: "The state found a resident did not get timely medical care",
        text: "The resident fell on March 22, 2025 and told staff they were not hurt. On March 29 staff found them confused, with abnormally high blood pressure, and called an ambulance. They died at the hospital on April 25. The state said the fall did not cause the stroke they had there, and did not substantiate that the home was responsible for the death. It said additional penalties were under review.",
        quote: "did not inform any medication tech, nurse, or manager about this fall",
      },
      {
        date: "2026-08-25",
        title: "The latest yearly inspection",
        text: "The inspector toured the home and checked files and medications. People interviewed mentioned wait times and staff missing work. The report says residents felt cared for.",
        quote: "No deficiencies were cited per California Code of Regulations.",
      },
      {
        date: "2026-11-18",
        title: "The state found slow answers to call buttons",
        text: "The state reviewed about 1,818 calls from two one-week periods. It also substantiated a complaint that staff yelled at a resident. The director said the home is now fully staffed.",
        quote: "7 calls remained unanswered for more than one hour",
      },
    ],
  },
  homesTitle: "All eight Chula Vista homes with 50 or more beds",
  homesIntro: "Citations on the state’s page for each home. Bonita Villa has the most, Ivy Park at Otay Ranch the second most and Westmont at San Miguel Ranch the third most. Veterans Home Chula Vista has none and Fredericka Manor has one. We compared Bonita Villa with Ivy Park at Otay Ranch because they are the closest in size and the state’s list for each starts in the same month.",
  homes: [
    bonitaVilla,
    otayRanch,
    westmont,
    {
      name: "ActivCare at Rolling Hills Ranch",
      href: page("activcare-at-rolling-hills-ranch-603431"),
      license: "374603431",
      beds: 80,
      visits: 19,
      citations: 7,
    },
    { name: "The Pasea", href: page("pasea-the-604968"), license: "374604968", beds: 180, visits: 5, citations: 3 },
    ivyBonita,
    {
      name: "Fredericka Manor",
      href: page("fredericka-manor-603402"),
      license: "374603402",
      beds: 560,
      visits: 20,
      citations: 1,
    },
    {
      name: "Veterans Home Chula Vista",
      href: page("veterans-home-chula-vista-601005"),
      license: "374601005",
      beds: 55,
      visits: 11,
      citations: 0,
    },
  ],
  othersTitle: "State findings at Westmont and Ivy Park at Bonita",
  others: [
    {
      home: westmont,
      note: "Licensed since February 2015.",
      findings: [
        {
          date: "2026-02-12",
          title: "The state found a resident left unsupervised and fell",
          text: "It happened on September 14, 2024. The state charged a $500 penalty and said an additional one was under review. Staff denied that the resident showed signs of serious injury. A complaint that staff did not arrange medical care was not substantiated.",
          quote: "sustain an unwitnessed fall that resulted in serious injury",
        },
        {
          date: "2026-09-16",
          title: "The state found a resident with pressure injuries was not turned often enough",
          text: "The complaint was from November 2024. The state also found too few staff to meet memory care residents’ needs on time.",
          quote: "R1's repositioning needs were not consistently met",
        },
      ],
    },
    {
      home: ivyBonita,
      note: "Its current license began in September 2024.",
      findings: [
        {
          date: "2026-01-15",
          title: "The state found a freezer and washers not kept in good repair",
          text: "The freezer’s thermostat read between 43 and 49 degrees. The inspector saw that the food in it was still frozen. The home said it had replaced some machines and was getting the thermostat repaired.",
          quote: "The freezer equipment is not consistently maintaining proper temperature",
        },
        {
          date: "2026-01-15",
          title: "The state found the home was not clean during a renovation",
          text: "Two staff described drywall dust on the second floor. The executive director said the contractor was supposed to vacuum each night.",
          quote: "the dust covered the second-floor common area for at least two weeks",
        },
        {
          date: "2026-09-28",
          title: "The latest yearly inspection",
          text: "The inspector toured assisted living and memory care and checked rooms, food, medication storage, and staff and resident files. All washers and dryers worked.",
          quote: "No deficiencies were observed or cited during today's annual inspection.",
        },
      ],
    },
  ],
  limits: [
    {
      title: "How we counted",
      text: "Visits and citations are the totals on the state’s page for each home, read on December 24, 2026. The state keeps about five years of reports there, and the newest visits may not be posted yet. The lists for Bonita Villa and Ivy Park at Otay Ranch both start in April 2022. Each count covers a home’s current license only, and some lists are shorter: the one for Ivy Park at Bonita starts in September 2024. When the state replaces a report, it counts the citation again, so some findings can count twice.",
    },
    {
      title: "Why some homes get more visits",
      text: "The state visits every home for a yearly inspection and again for each complaint. A home with more complaints gets more visits and more chances to be cited. The state visited Bonita Villa on nine days in August 2026.",
    },
    {
      title: "What the terms mean",
      text: "A citation is a licensing inspector’s finding. Homes can appeal. “Not substantiated” means the state did not have enough evidence to prove the complaint. It does not mean the event did not happen. In the quotes, R1, R2 and so on are residents.",
    },
    {
      title: "Responses from the homes",
      text: "The homes’ responses on this page come from the state reports. We have not asked the homes for comment. The state’s pages show no license action pending against any of the eight homes.",
    },
  ],
};
