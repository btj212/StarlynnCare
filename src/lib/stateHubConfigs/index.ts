export { caStateConfig } from "./ca";
export { orStateConfig } from "./or";
export { waStateConfig } from "./wa";
export { mnStateConfig } from "./mn";
export { txStateConfig } from "./tx";
export { utStateConfig } from "./ut";
export { ilStateConfig } from "./il";
export { paStateConfig } from "./pa";
export { azStateConfig } from "./az";
export { moStateConfig } from "./mo";
export { coStateConfig } from "./co";
export type { StateHubConfig, EditorialCard, FaqItem } from "./types";
export { buildStateStatItems, buildStateStatFootnotes } from "./types";

import { caStateConfig } from "./ca";
import { orStateConfig } from "./or";
import { waStateConfig } from "./wa";
import { mnStateConfig } from "./mn";
import { txStateConfig } from "./tx";
import { utStateConfig } from "./ut";
import { ilStateConfig } from "./il";
import { paStateConfig } from "./pa";
import { azStateConfig } from "./az";
import { moStateConfig } from "./mo";
import { coStateConfig } from "./co";
import { onlineState, type OnlineState } from "@/lib/states/online";
import type { StateHubConfig } from "./types";

const CONFIGS: Record<string, StateHubConfig> = {
  california: caStateConfig,
  oregon: orStateConfig,
  washington: waStateConfig,
  minnesota: mnStateConfig,
  texas: txStateConfig,
  utah: utStateConfig,
  illinois: ilStateConfig,
  pennsylvania: paStateConfig,
  arizona: azStateConfig,
  missouri: moStateConfig,
  colorado: coStateConfig,
};

/** Returns the rich hub config for a state slug, or null if only the thin index should render. */
export function getStateHubConfig(stateSlug: string): StateHubConfig | null {
  const online = onlineState(stateSlug);
  if (online) return onlineHubConfig(online);
  return CONFIGS[stateSlug] ?? null;
}

/** A state loaded from its own website. It has no articles of its own yet. */
function onlineHubConfig(state: OnlineState): StateHubConfig {
  return {
    stateSlug: state.slug,
    stateCode: state.code,
    stateName: state.name,
    edition: "Vol. 01",
    methodologySteps: state.methodologySteps,
    editorialCards: [],
    stateArticles: [],
    guidesHref: `/${state.slug}/guides`,
    comingCounties: [],
    faqs: state.faqs,
    regulatorAbbr: state.agencyShort,
    inspectionSrc: state.agencyLong,
    showZipSearch: false,
    hasSevereCitationData: state.severity !== undefined,
    ...(state.severity ? { severeLabel: `${state.severity.seriousTerm} citations in the last 24 months` } : {}),
  };
}

/**
 * Source line on a city or county stat block. The hub config is the
 * abbreviation. A missing config does not fall through to another state.
 */
export function cityStatSource(stateSlug: string): string {
  return getStateHubConfig(stateSlug)?.regulatorAbbr ?? "state";
}
