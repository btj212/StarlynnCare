import type { StateProfileConfig, SeverityTone } from "@/lib/states/profileConfig";
import type { Deficiency } from "@/lib/types";
import { topTierLabel, txLetter } from "@/lib/states/severityScale";

/**
 * HHSC's scope and severity letter (26 TAC §553.751). Same letters as the
 * federal nursing-home grid, but the state's own words: J to L is "immediate
 * threat". A citation stored as "0" has no letter, so it gets no tag.
 */
function txFormatSeverityTag(d: Deficiency): { label: string; tone: SeverityTone } | null {
  const top = topTierLabel("TX", d);
  if (top) return top;
  const letter = txLetter(d);
  if (!letter) return null;
  return "DEF".includes(letter)
    ? { label: "Potential for harm", tone: "warn" }
    : { label: "Potential for minimal harm", tone: "info" };
}

export const txProfileConfig: StateProfileConfig = {
  code: "TX",
  agencyShort: "HHSC",
  agencyLong: "Texas Health & Human Services Commission · Long-Term Care Regulation",
  citationPrefix: "26 TAC §",
  inspectionWindowMonths: 36,
  timelineWindowMonths: 24,
  formatSeverityTag: txFormatSeverityTag,
  formNameForDeficiency: () => null,
  rulebook: [],
  deficiencyTextIsRuleOnly: true,
  recordNote:
    "HHSC's file lists the rule behind each citation and how serious the state rated it. It does not include what the inspector wrote.",
};
