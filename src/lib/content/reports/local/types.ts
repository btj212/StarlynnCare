/**
 * Local inspection reports: one page per area at /reports/local/<slug>.
 *
 * Every number comes from the state's own page for the home. Every quote is
 * copied from a state report read on the state's site. Do not add a home, a
 * count or a quote that was not checked there.
 */

export type LocalHome = {
  name: string;
  /** Page on this site, when the home has one. */
  href?: string;
  license: string;
  beds: number;
  /** Visits and citations on the state's page for the home. */
  visits: number;
  citations: number;
};

export type LocalFinding = {
  /** Report date, ISO. */
  date: string;
  title: string;
  text: string;
  /** Exact words from the report. */
  quote?: string;
};

export type PairedHome = LocalHome & {
  residents: number;
  /** Date of the inspection that gave the resident count, ISO. */
  residentsOn: string;
  /** First visit in the state's list, ISO. */
  firstVisit: string;
  complaints: number;
  /** A license action the state lists as pending, in one sentence. */
  licenseNote?: string;
};

export type LocalReport = {
  slug: string;
  area: string;
  metaTitle: string;
  description: string;
  /** Headline in three short sentences. The middle one is set in rust. */
  headline: [string, string, string];
  dek: string;
  published: string;
  checkedLabel: string;
  cited: PairedHome;
  clear: PairedHome;
  sameComplaint?: {
    title: string;
    intro: string;
    cited: LocalFinding & { result: string };
    clear: LocalFinding & { result: string };
  };
  citedFindings: { title: string; intro: string; findings: LocalFinding[] };
  clearRecord: { title: string; intro: string; visitGroups: { count: number; label: string }[]; findings: LocalFinding[] };
  homesTitle: string;
  homesIntro: string;
  homes: LocalHome[];
  others: { home: LocalHome; note: string; findings: LocalFinding[] }[];
  othersTitle: string;
  limits: { title: string; text: string }[];
};
