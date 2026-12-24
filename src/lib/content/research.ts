/**
 * Single source of truth for the /research hub. Each entry corresponds to one
 * standalone analysis page or one flagship report.
 *
 * Adding a new analysis: create the page file under `src/app/research/<slug>/`
 * and append the entry here. The hub, llms.txt, and sitemap all read from this
 * registry so URLs stay in sync.
 */

export type ResearchKind = "analysis" | "flagship-report";

export type ResearchEntry = {
  href: string;
  kind: ResearchKind;
  title: string;
  dek: string;
  scope: string;
  bylineDate: string;
  /** One-line numerical headline shown on the hub card. */
  headlineFinding: string;
};

export const RESEARCH_INDEX: ResearchEntry[] = [
  {
    href: "/research/memory-care-serious-citations-by-state",
    kind: "analysis",
    title: "Serious citations at memory care homes, by state",
    dek: "Published homes, homes with an inspection on file, and homes with a serious citation in the last 24 months. The count matches /data. The note under each state says what that profile calls its top tag.",
    scope: "All covered states",
    bylineDate: "October 2026",
    headlineFinding: "Serious-citation homes, counted by state",
  },
  {
    href: "/reports/california-rcfe-repeat-citations-2026",
    kind: "flagship-report",
    title:
      "About 1 in 8 assisted living homes in 22 California counties was cited twice within 12 months under the same rule",
    dek: "State inspection records for 5,245 licensed homes in 22 California counties, January 2022 to December 2026. Includes results by home size, the rules with the most homes cited twice, and the records of four homes.",
    scope: "California, 22 counties",
    bylineDate: "December 2026",
    headlineFinding: "660 of 5,245 homes cited twice within 12 months under one rule",
  },
  {
    href: "/research/california-cost-vs-quality",
    kind: "analysis",
    title: "In California memory care, price is no guarantee of quality",
    dek: "Pearson r = 0.27 between county-median monthly cost and citation severity in a May 2026 study of 484 California memory care facilities — essentially flat. The most expensive county is not the worst-cited county.",
    scope: "California",
    bylineDate: "May 2026",
    headlineFinding: "r = 0.27 price–severity correlation",
  },
  {
    href: "/research/california-memory-care-violations",
    kind: "analysis",
    title:
      "What inspectors actually cite at California memory care facilities",
    dek: "Of every CDSS deficiency on file for publishable California memory care homes, only a small share falls under the dementia-specific statutes. Home, citation, and §87705/§87706 counts are live from the database.",
    scope: "California",
    bylineDate: "May 2026",
    headlineFinding: "1,069 staffing-inadequacy mentions",
  },
  {
    href: "/research/california-geographic-equity",
    kind: "analysis",
    title:
      "High-income California ZIPs do not have better memory care records",
    dek: "In a May 2026 study of 484 California homes, ZIP-level household income explained almost none of the variation in deficiency rates (r = 0.23). The highest-income quartile averaged 1.32 deficiencies per inspection; the lowest averaged 0.52.",
    scope: "California",
    bylineDate: "May 2026",
    headlineFinding: "r = 0.23 income–deficiency correlation",
  },
  {
    href: "/research/california-inspection-seasonality",
    kind: "analysis",
    title:
      "California memory care citations cluster in fall — and almost never on weekends",
    dek: "August carries the highest single-month citation count, fall is the highest-citation season, and weekends see almost no inspections — meaning many facilities go unobserved Saturday through Sunday.",
    scope: "California",
    bylineDate: "May 2026",
    headlineFinding: "692 citations in August alone",
  },
];
