/**
 * Reviewer notes stay out of the phrases the public pages already refuse.
 * "Inspection record" is the document and is allowed. "on record" and
 * "no citations" need a window in the same sentence.
 */

const BANNED: { name: string; pattern: RegExp; qualify?: boolean }[] = [
  { name: "top-rated", pattern: /top-rated/i },
  { name: "Top N%", pattern: /Top \d+%/i },
  { name: "ranked in the top", pattern: /ranked in the top/i },
  { name: "None on record", pattern: /None on record/ },
  { name: "on record", pattern: /\bon record\b/i, qualify: true },
  { name: "best", pattern: /\bbest\b(?!-)/i },
  { name: "rank", pattern: /\brank(?:ed|ing|ings)?\b/i },
  { name: "percentile", pattern: /\bpercentiles?\b/i },
  { name: "top performers", pattern: /top performers/i },
  { name: "no citations", pattern: /\bno citations\b/i, qualify: true },
  { name: "clean record", pattern: /clean record/i },
];

const WINDOW_QUALIFIER =
  /last 3 years|last three years|in 3 yrs|36 months|3-year|three-year|all years|records we hold|in that window/i;

export function findBannedPhrases(text: string): string[] {
  const found: string[] = [];
  for (const rule of BANNED) {
    if (!rule.pattern.test(text)) continue;
    if (rule.qualify && WINDOW_QUALIFIER.test(text)) continue;
    found.push(rule.name);
  }
  return found;
}
