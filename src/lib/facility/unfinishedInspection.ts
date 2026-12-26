/**
 * California inspectors sometimes stop before an annual inspection is done and
 * say so in the report. The visit then holds no citations because parts were
 * never checked, and the page printed "No findings" (December 26, 2026: 400 of
 * 13,254 California inspections in three years).
 *
 * Reads the inspector's own sentence. A sentence about an earlier visit, or a
 * visit that finishes one, does not count.
 */
const ABOUT_ANOTHER_VISIT =
  /pre-?licens|post-?licens|(initiated|started|began) on|in response to|\bif\b|previous|prior to|conducted an?\b|to conduct an? (unannounced )?(annual |required )?continuation|continued? from|\b(return|continuation|subsequent|additional|another) visit (was|were|is being) (conducted|made|completed|done)|\b(LPAs?|analysts?) returned\b/i;

const NOT_FINISHED = [
  /\b(unable|not able) to (fully )?(complete|finish) (the |this |today['\u2019]s |an? )?((full|entire|required) )*(annual|inspection|visit|required|1[- ]year)/i,
  /\b(inspection|annual(?! (\w+ )?training))\b.{0,30}\b(is|was|were|could|has|have) ?(not|n['\u2019]t) (be |been )?(completed?|finished)\b/i,
  /\b(return|come back|additional visit|another visit|subsequent visit|return visit)\b.{0,90}\b(complete|continue|finish|conclude)\b.{0,40}\b(annual(?! (\w+ )?training)|inspection|visit)\b/i,
  /\bcontinuation\b.{0,40}\b(will be (conducted|completed|necessary|needed|required|scheduled)|to be conducted|is (required|needed|necessary))\b/i,
  /\brequires? an? (annual )?continuation\b/i,
  /\bdue to (lack of |insufficient )?time\b.{0,60}\b(will (need to |have to )?return|to return|subsequent visit|additional visit|continuation)\b(?!.{0,80}(civil penalt|deliver|issue|assess))/i,
];

export const NOT_FINISHED_LABEL = "Inspection not finished";

type Visit = {
  is_complaint: boolean;
  inspection_type: string | null;
  raw_data: { narrative?: string } | null;
};

/** The inspector's sentence saying the inspection was not finished, or null. */
export function unfinishedInspectionSentence(stateCode: string | null | undefined, visit: Visit): string | null {
  if ((stateCode ?? "").toUpperCase() !== "CA") return null;
  if (visit.is_complaint || visit.inspection_type !== "inspection") return null;
  const text = (visit.raw_data?.narrative ?? "").replace(/\s+/g, " ").trim();
  for (const part of text.split(/(?<=[.!?;*])\s+/)) {
    // Reports carry form line numbers: "1 2 3 4 5 ... 32 Due to time constraints".
    const sentence = part.replace(/(?:\b\d{1,2} ){4,}/g, "").trim();
    if (ABOUT_ANOTHER_VISIT.test(sentence)) continue;
    if (NOT_FINISHED.some((pattern) => pattern.test(sentence))) return sentence;
  }
  return null;
}
