import type { StatItem } from "@/components/editorial/StatBlock";
import type { StateHubData } from "@/lib/data/stateHub";
import type { ArticleTag } from "@/lib/content/articleRegistry";
import { recordDateLines } from "@/lib/data/stateRecordDates";
import { orHomeWithholdsCitationClaims } from "@/lib/facility/orHold";

export type EditorialCard = {
  kind: string;
  title: string;
  desc: string;
  meta: string;
  href: string | null;
  live: boolean;
};

/**
 * A state-specific guide page declared directly in the state config.
 * These supplement the shared ARTICLE_REGISTRY entries for a state.
 * `slug` is relative (e.g. "type-a-b-c-licensing") — the full path is
 * `/${stateSlug}/${slug}`.
 */
export type StateArticle = {
  slug: string;
  title: string;
  desc: string;
  tags: ArticleTag[];
  live: boolean;
};

export interface StateHubConfig {
  stateSlug: string;
  stateCode: string;
  stateName: string;
  /** Hero volume label e.g. "Vol. 01". */
  edition: string;
  /** Methodology steps (state-specific regulator language). */
  methodologySteps: ReadonlyArray<{ n: string; t: string; p: string }>;
  /** Editorial article cards for § 04. */
  editorialCards: EditorialCard[];
  /**
   * State-specific guide pages. Each entry corresponds to a page at
   * `/[stateSlug]/[slug]`. Used by the per-state guides index.
   */
  stateArticles: StateArticle[];
  /**
   * The href for the "all guides" link on this state's hub.
   * CA → "/library" (owns the main library).
   * All other states → "/{stateSlug}/guides".
   */
  guidesHref: string;
  /** County names to show as "coming soon" in the browse grid. */
  comingCounties: readonly string[];
  /** FAQ set for § 06. */
  faqs: FaqItem[];
  /** Primary regulator abbreviation: "CDSS", "Oregon DHS", "DSHS", "MDH", "HHSC". */
  regulatorAbbr: string;
  /** Secondary source label for inspection counts. */
  inspectionSrc: string;
  /** Whether the ZIP search form is shown on the hub's hero. */
  showZipSearch: boolean;
  /**
   * Set to false for states where the `deficiencies` table is not populated
   * (e.g. AZ, IL — inspection-level totals only). When false, `buildStateStatItems`
   * omits the "Severe deficiencies" stat rather than showing a misleading "0".
   */
  hasSevereCitationData?: boolean;
  /** Names the levels in the "severe" count, where the state names them. */
  severeLabel?: string;
}

export interface FaqItem {
  q: string;
  a: string;
}

/**
 * Dates under a state hub StatBlock: the newest visit on file and the day
 * records were last added, per source. Empty when the dates could not be read.
 */
export function buildStateStatFootnotes(
  stats: StateHubData["stats"],
  config: StateHubConfig,
): string[] {
  return recordDateLines(stats.recordDates, config.regulatorAbbr);
}

/** Builds the standard 4 stat items for a state hub. */
export function buildStateStatItems(
  stats: StateHubData["stats"],
  config: StateHubConfig,
): StatItem[] {
  const { stateName, regulatorAbbr, inspectionSrc, hasSevereCitationData = true } = config;
  const nursingHomes = stats.nursingHomes ?? 0;
  const source = stats.recordDates?.cms ? `${regulatorAbbr} / CMS` : regulatorAbbr;
  return [
    {
      n: stats.facilities > 0 ? stats.facilities.toLocaleString() : "0",
      label:
        nursingHomes > 0
          ? `Licensed facilities indexed across ${stateName}, including ${nursingHomes.toLocaleString()} nursing ${nursingHomes === 1 ? "home" : "homes"}`
          : `Licensed facilities indexed across ${stateName}`,
      src: source,
    },
    {
      n: stats.inspections > 0 ? stats.inspections.toLocaleString() : "0",
      label: "State inspections in the last 24 months",
      src: inspectionSrc,
    },
    ...(hasSevereCitationData && !orHomeWithholdsCitationClaims({ state: config.stateCode })
      ? [
          {
            n: stats.severeCitations > 0 ? stats.severeCitations.toLocaleString() : "0",
            label: config.severeLabel ?? "Severe deficiencies on file in the last 24 months",
            src: source,
          },
        ]
      : []),
  ];
}
