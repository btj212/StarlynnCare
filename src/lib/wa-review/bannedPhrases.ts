/**
 * This review tool blocks wording the public pages refuse, and it also
 * blocks any mention of memory care, dementia, or Alzheimer. There is no
 * window exception here. The home's own name is removed before the check,
 * so a name such as Best Choice does not trip "best".
 */

const BANNED: { name: string; pattern: RegExp }[] = [
  { name: "does not offer memory care", pattern: /does not offer memory care/i },
  { name: "memory care", pattern: /memory care/i },
  { name: "dementia", pattern: /\bdementia\b/i },
  { name: "Alzheimer", pattern: /\balzheimers?\b/i },
  { name: "top-rated", pattern: /top-rated/i },
  { name: "clean record", pattern: /clean record/i },
  { name: "zero citations", pattern: /zero citations/i },
  { name: "0 citations", pattern: /\b0 citations\b/i },
  { name: "no citations", pattern: /\bno citations\b/i },
  { name: "on record", pattern: /\bon record\b/i },
  { name: "best", pattern: /\bbest\b/i },
  { name: "rank", pattern: /\brank(?:ed|ing|ings)?\b/i },
  { name: "percentile", pattern: /\bpercentiles?\b/i },
];

const NAME_SUFFIXES = [
  " adult family home llc",
  " adult family home",
  " afh llc",
  " afh",
  " llc",
  " inc",
];

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

/** Official name plus the shorter form a letter uses, longest first. */
export function homeNameForms(name: string): string[] {
  const forms: string[] = [];
  let current = name.trim();
  let guard = 0;
  while (current.length >= 4 && guard < 6) {
    guard += 1;
    forms.push(current);
    const lower = current.toLowerCase();
    const suffix = NAME_SUFFIXES.find((item) => lower.endsWith(item));
    if (!suffix) break;
    current = current.slice(0, current.length - suffix.length).trim();
  }
  forms.sort((a, b) => b.length - a.length);
  return forms;
}

export function textWithoutHomeName(text: string, facilityName: string | null | undefined): string {
  if (!facilityName) return text;
  let out = text;
  for (const form of homeNameForms(facilityName)) {
    out = out.replace(new RegExp(escapeRegExp(form), "ig"), " ");
  }
  return out;
}

export function findBannedPhrases(
  text: string,
  facilityName?: string | null,
): string[] {
  const scanned = textWithoutHomeName(text, facilityName);
  const found: string[] = [];
  for (const rule of BANNED) {
    if (rule.pattern.test(scanned)) found.push(rule.name);
  }
  return found;
}
